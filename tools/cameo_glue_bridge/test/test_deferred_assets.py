"""File-backed native inputs remain explicit, pinned and verified through execution."""
from copy import deepcopy
from pathlib import Path
import shutil
import tempfile
import unittest
from xml.etree import ElementTree as ET

from cameo_glue_bridge.contracts import atomic_json, read_json, sha
from cameo_glue_bridge.layout import (load_layout, materialize, parse_xml, target_element,
                                     verify_asset_bindings, xml_bytes)
from cameo_glue_bridge.layout_campaign import prepare
from cameo_glue_bridge.layout_sampling import sample_study
from cameo_glue_bridge.layout_worker import run
from test_layout_pipeline import fixture, NativeFixture


class DeferredAssetsTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(); self.root = Path(self.temporary.name)
        self.study, self.definition, self.profile = fixture(self.root)
        self.path = self.study.parent/'three-station-bench/layout.json'
        self.layout = read_json(self.path)
        self.target = dict(selector="./simobj[@name='Controller']/inputs/response", value_type='real_array',
            create_if_missing=True, owner_selector="./simobj[@name='Controller']",
            owner_type='Fixture::Controller', input_name='response', require_nonempty=True)
        self.layout['targets']['response'] = self.target
        self.layout['assets'][0]['bindings'].append(dict(target='response', pointer='/response'))
        self.values = [1.23456789123e-12, 0., -2.34567891234e8]
        self.save()
        NativeFixture.calls = 0; NativeFixture.write_final = True

    def tearDown(self): self.temporary.cleanup()

    def save(self):
        atomic_json(self.path.parent/'unit.json', dict(bias=2.5, response=self.values))
        self.layout['assets'][0]['sha256'] = sha(self.path.parent/'unit.json')
        atomic_json(self.path, self.layout)
        self.definition['layouts'][0]['sha256'] = sha(self.path)
        atomic_json(self.study, self.definition)

    def row(self): return sample_study(self.study)['rows'][0]

    def test_absent_input_is_created_only_in_memory_and_filled_from_the_pinned_asset(self):
        template = self.path.parent/'template.xml'; original = template.read_bytes()
        loaded = load_layout(self.path)
        self.assertEqual(template.read_bytes(), original)
        self.assertIsNone(parse_xml(original).find(self.target['selector']))
        root, wire = materialize(self.path, self.row())
        self.assertEqual(template.read_bytes(), original)
        self.assertIn(b'<response>{', wire)
        self.assertEqual(target_element(root, self.target).text, '{1.23456789123e-12,0,-234567891.234}')
        verify_asset_bindings(loaded, root, self.path, native_rounding=False)
        for key in ('create_if_missing', 'owner_selector', 'owner_type', 'input_name'):
            self.target.pop(key)
        self.save()
        with self.assertRaisesRegex(ValueError, 'exactly one existing element'):
            load_layout(self.path)

    def test_missing_input_container_can_be_created_but_never_a_missing_owner(self):
        row = self.row(); row['overrides'].pop('gain')
        template = self.path.parent/'template.xml'; root = parse_xml(template.read_bytes())
        owner = root.find(self.target['owner_selector']); owner.remove(owner.find('./inputs'))
        # This fixture's sampled gain target still needs its existing container.
        del self.layout['targets']['gain']
        self.definition['parameters'][1]['targets']['three-station-bench'] = []
        template.write_bytes(xml_bytes(root)); self.layout['template']['sha256'] = sha(template); self.save()
        row['layout_sha256'] = sha(self.path)
        materialized, _ = materialize(self.path, row)
        self.assertIsNotNone(target_element(materialized, self.target))
        root.remove(owner); template.write_bytes(xml_bytes(root))
        self.layout['template']['sha256'] = sha(template); self.save()
        with self.assertRaisesRegex(ValueError, 'existing object'):
            load_layout(self.path)

    def test_creation_needs_an_exact_anchored_owner_type_input_and_single_asset(self):
        original = deepcopy(self.layout)
        invalid = [dict(owner_selector=".//simobj[@name='Controller']"), dict(owner_type='Fixture::Wrong'),
            dict(input_name='../references/response'), dict(selector="./simobj[@name='Controller']/references/response"),
            dict(create_if_missing='true'), dict(attribute='type')]
        for changes in invalid:
            with self.subTest(changes=changes):
                self.layout = deepcopy(original); self.layout['targets']['response'].update(changes); self.save()
                with self.assertRaises(ValueError): load_layout(self.path)
        self.layout = deepcopy(original); self.layout['assets'][0]['bindings'].pop(); self.save()
        with self.assertRaisesRegex(ValueError, 'immutable asset binding'):
            load_layout(self.path)
        self.layout = deepcopy(original)
        self.layout['assets'][0]['bindings'].append(dict(target='response', pointer='/response')); self.save()
        with self.assertRaisesRegex(ValueError, 'multiply assigned'):
            load_layout(self.path)

    def test_deferred_response_cannot_be_empty_or_silently_left_unmaterialized(self):
        self.values = []; self.save()
        with self.assertRaisesRegex(ValueError, 'cannot be empty'): load_layout(self.path)
        self.target.pop('require_nonempty'); self.save()
        with self.assertRaisesRegex(ValueError, 'cannot be empty'): load_layout(self.path)
        self.values = [[]]; self.save()
        with self.assertRaisesRegex(ValueError, 'cannot be empty'): load_layout(self.path)
        self.values = [1.]; self.save()
        raw = parse_xml((self.path.parent/'template.xml').read_bytes())
        target_element(raw, self.layout['targets']['bias']).text = '2.5'
        with self.assertRaisesRegex(ValueError, 'exactly one existing element'):
            verify_asset_bindings(self.layout, raw, self.path)

    def test_native_rounding_preserves_every_nested_value_shape_order_and_zero(self):
        self.values = [[1.23456789123e-12, 0.], [-2.34567891234e8, 9.87654321e-4]]; self.save()
        root, _ = materialize(self.path, self.row()); value = target_element(root, self.target)
        value.text = '{{1.23457e-12,0},{-2.34568e8,0.000987654}}'
        verify_asset_bindings(self.layout, root, self.path)
        for malformed in ('{{1.23457e-12,1e-99},{-2.34568e8,0.000987654}}',
                '{{0,1.23457e-12},{-2.34568e8,0.000987654}}',
                '{1.23457e-12,0,-2.34568e8,0.000987654}',
                '{{1.23458e-12,0},{-2.34568e8,0.000987654}}'):
            with self.subTest(malformed=malformed):
                value.text = malformed
                with self.assertRaisesRegex(ValueError, 'asset value differs'):
                    verify_asset_bindings(self.layout, root, self.path)
        value.text = None
        for row_index, row in enumerate((('1.23457e-12', '0'), ('-2.34568e8', '0.000987654'))):
            child = ET.SubElement(value, '_'+str(row_index))
            for index, number in enumerate(row): ET.SubElement(child, '_'+str(index)).text = number
        verify_asset_bindings(self.layout, root, self.path)
        value[0].tag = '_1'
        with self.assertRaisesRegex(ValueError, 'shape or ordering'):
            verify_asset_bindings(self.layout, root, self.path)

    def test_worker_applies_external_coefficients_and_rejects_changed_final_calibration(self):
        result = prepare(self.study, self.profile, self.root/'prepared')
        shutil.copytree(result['input_directory'], result['campaign']['input_bundle']['path'])
        request = result['campaign']['jobs'][0]['request']
        outcome = run(request, self.profile['deployment'], runner_factory=NativeFixture)
        self.assertEqual(outcome['receipt']['execution_status'], 'complete')
        final = Path(outcome['archive'])/outcome['receipt']['final_configuration']['path']
        self.assertIn(b'<response>{', final.read_bytes())

        class CorruptCalibration(NativeFixture):
            def run(self, configuration, directory, **kwargs):
                produced = super().run(configuration, directory, **kwargs)
                path = Path(produced.directory)/'Executor.xml'; changed = parse_xml(path.read_bytes())
                target_element(changed, self_target).text = '{0}'
                path.write_bytes(xml_bytes(changed))
                return produced

        self_target = self.target
        request = result['campaign']['jobs'][2]['request']
        outcome = run(request, self.profile['deployment'], runner_factory=CorruptCalibration)
        self.assertEqual(outcome['receipt']['execution_status'], 'worker-error')
        detail = read_json(Path(outcome['archive'])/'outcome.json')
        self.assertIn('asset value differs: response', detail['error'])


if __name__ == '__main__': unittest.main()
