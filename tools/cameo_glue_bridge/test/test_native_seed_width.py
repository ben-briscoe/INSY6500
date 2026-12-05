"""Native seed encoding must retain physical streams and reject native clamping."""
from pathlib import Path
import shutil
import tempfile
import unittest
from xml.etree import ElementTree as ET

from cameo_glue_bridge.contracts import atomic_json, read_json, sha
from cameo_glue_bridge.layout import parse_xml, xml_bytes
from cameo_glue_bridge.layout_campaign import prepare
from cameo_glue_bridge.layout_sampling import sample_study, SEED_VERSION, NATIVE_SEED_MAPPING_VERSION
from cameo_glue_bridge.layout_worker import run
import test_layout_pipeline as fixtures


class NativeSeedWidthTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(); self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.study, self.definition, self.profile = fixtures.fixture(self.root)

    def declare_executor_width(self):
        for reference in self.definition['layouts']:
            path = self.study.parent/reference['path']; layout = read_json(path)
            layout['targets'][layout['executor_seed_target']]['native_seed_bits'] = 32
            atomic_json(path, layout); reference['sha256'] = sha(path)
        atomic_json(self.study, self.definition)

    def test_executor_fold_does_not_change_medium_detector_or_master_streams(self):
        before = sample_study(self.study)
        self.declare_executor_width()
        after = sample_study(self.study)
        self.assertEqual(before['seed_version'], SEED_VERSION)
        self.assertEqual(after['seed_version'], SEED_VERSION)
        self.assertEqual(after['native_seed_mapping_version'], NATIVE_SEED_MAPPING_VERSION)
        for old, new in zip(before['rows'], after['rows']):
            for field in ('scenario_id', 'environment_id', 'parameters', 'overrides', 'medium_seeds', 'detector_seeds'):
                self.assertEqual(old[field], new[field])
            semantic = int(old['seed_values']['executor-seed'])
            self.assertEqual(new['semantic_seed_values']['executor-seed'], str(semantic))
            self.assertEqual(int(new['seed_values']['executor-seed']), (semantic ^ (semantic >> 32)) & 0xffffffff)
            self.assertLess(int(new['seed_values']['executor-seed']), 2**32)
            self.assertEqual(old['seed_values']['medium-seed'], new['seed_values']['medium-seed'])
            self.assertEqual(old['seed_values']['detector-seed'], new['seed_values']['detector-seed'])
        self.assertGreater(len({row['seed_values']['executor-seed'] for row in after['rows']}), 1)

    def test_actual_final_xml_seed_clamp_is_not_a_verified_scientific_result(self):
        self.declare_executor_width()
        prepared = prepare(self.study, self.profile, self.root/'prepared')
        shutil.copytree(prepared['input_directory'], prepared['campaign']['input_bundle']['path'])
        class ClampNative(fixtures.NativeFixture):
            def run(self, configuration, directory, **kwargs):
                result = super().run(configuration, directory, **kwargs)
                path = Path(result.directory)/'Executor.xml'; xml = parse_xml(path.read_bytes())
                xml.find(".//simobj[@name='Executor']/inputs/seed").text = '4294967295'
                path.write_bytes(xml_bytes(xml))
                return result
        fixtures.NativeFixture.write_final = True
        request = prepared['campaign']['jobs'][0]['request']
        result = run(request, self.profile['deployment'], runner_factory=ClampNative)
        self.assertEqual(result['receipt']['execution_status'], 'worker-error')
        outcome = read_json(Path(result['archive'])/'outcome.json')
        self.assertIn('named seed differs: executor-seed', outcome['error'])
        self.assertTrue(any((self.root/'scratch').iterdir()))


if __name__ == '__main__':
    unittest.main()
