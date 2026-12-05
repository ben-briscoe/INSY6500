"""Native shared-hardware catalog coherence; no SysML parser or live Cameo proof."""

import hashlib
import json
import re
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'python'))
from glue_cameo.audit import resolve_definition_bindings, validate_manifest


class SharedOpticsCatalogTests(unittest.TestCase):
    def setUp(self):
        self.source = ROOT / 'library/GlueOptics.sysml'
        self.authored = json.loads((ROOT / 'bindings/glue-optics-authored.json').read_text())
        self.manifest = json.loads((ROOT / 'bindings/glue-optics.json').read_text())
        self.provenance = json.loads(self.source.with_suffix('.provenance.json').read_text())
        ownership = json.loads((ROOT / 'library/source-ownership.json').read_text())
        headers = {'src/glue/optics/api/GaussianEmission.hpp',
                   'src/glue/optics/api/DetectorGeometry.hpp',
                   'src/glue/optics/objects/GaussianEmitter.hpp',
                   'src/glue/optics/objects/DetectorGeometry.hpp',
                   'src/glue/optics/objects/GaussianRayEmission.hpp',
                   'src/glue/optics/objects/DetectorGeometryElement.hpp'}
        native = {row['native_type'] for row in ownership['definitions']
                  if row['native_type'] and (row['source_header'] in headers
                  or row['owning_cmake_target'] == 'glue_optics_wave_bridge')}
        self.definitions = {row['native_type']: row for row in self.manifest['definitions']
                            if row['native_type'] and row['native_type'] in native}
        dependencies = [json.loads((ROOT / 'bindings' / filename).read_text()) for filename in
                        ('glue-core.json', 'glue-models-api.json')]
        self.all_definitions = {row['sysml_type']: row for library in [*dependencies, self.manifest]
                                for row in library['definitions']}

    def definition(self, name):
        return next(row for row in self.definitions.values() if row['sysml_type'].endswith('::' + name))

    def test_types_match_native_facades_and_keep_owners_separate_from_evaluators(self):
        validate_manifest(self.manifest)
        self.assertEqual(len(self.definitions), 15)
        self.assertEqual(sum(row['role'] == 'model' for row in self.definitions.values()), 13)
        owners = [self.definition(name) for name in ('GaussianEmitter', 'DetectorGeometry', 'DeformableMirrorElement')]
        self.assertEqual({row['sysml_type'].split('::')[-1] for row in owners},
                         {'GaussianEmitter', 'DetectorGeometry', 'DeformableMirrorElement'})
        for name in ('GaussianRayEmission', 'GaussianWaveEmission'):
            self.assertNotIn('power', self.definition(name)['inputs'])
            self.assertNotIn('wavelength', self.definition(name)['inputs'])
            self.assertIn('emitter', self.definition(name)['references'])
        for name in ('LensWavePropagation', 'LensPupilPropagation'):
            self.assertIn('lens', self.definition(name)['references'])
            self.assertFalse(any('focal' in key.lower() for key in self.definition(name)['inputs']))
        self.assertIn('spectralResponse', self.definition('SpectralOpticalResponse')['references'])

    def test_removed_detector_geometry_is_derived_and_never_a_writable_native_input(self):
        text = self.source.read_text()
        for name, removed in {'DetectorGeometryCore': ['pixelPitch_m'],
                              'DetectorGeometryCamera': ['fpaColumns', 'fpaRows', 'geometryMode',
                                                         'pixelPitchX', 'pixelPitchY', 'centerX', 'centerY']}.items():
            definition = self.definition(name)
            effective = resolve_definition_bindings(definition, self.all_definitions, 'inputs')
            self.assertEqual(definition['absent_inputs'], removed)
            for feature in removed:
                self.assertNotIn(feature, effective)
                self.assertEqual(definition['non_native_features'][feature]['role'], 'observation')
                self.assertRegex(text, r'derived attribute ' + feature + r' : \w+ redefines ')
            self.assertNotIn('geometry', self.definition('DetectorGeometryCamera')['references'])
        self.assertIn('geometry', self.definition('DetectorGeometryCore')['references'])
        self.assertIn('detectorCore', self.definition('DetectorGeometryCamera')['references'])

    def test_shared_mirror_and_coating_keep_the_existing_state_owners(self):
        mirror = self.definition('DeformableMirrorElement')
        self.assertEqual(mirror['references']['surface']['contract']['target_type'], 'Api::Optics::MirrorSurface')
        self.assertEqual(mirror['references']['coating']['contract']['target_type'], 'Api::Optics::SpectralResponse')
        self.assertNotIn('responses', mirror['references'])
        self.assertNotIn('responseFaceIndices', mirror['inputs'])
        self.assertTrue(self.definition('DeformableMirrorReflection')['references']['mirror']['contract']['required'])
        self.assertIn('left handed', self.source.read_text())

    def test_source_fingerprints_and_semantic_roles_are_explicit(self):
        repository = ROOT.parents[1]
        for row in self.definitions.values():
            header = repository / row['source_contract']['header']
            self.assertEqual(hashlib.sha256(header.read_bytes()).hexdigest(), row['source_contract']['sha256'])
            self.assertNotIn('native_registration', row)
            self.assertNotIn('native_bases', row)
            self.assertEqual(row['constructible'], row['role'] == 'model')
            self.assertIn('semantic_bases', row)

    def test_candidate_has_no_layout_instances_and_keeps_qualification_limits_explicit(self):
        text = self.source.read_text()
        self.assertIsNone(re.search(r'^\s*view\s+', text, re.M))
        self.assertNotIn('part mcao', text)
        self.assertNotIn('part scao', text)
        self.assertNotIn('part uncorrected', text)
        self.assertTrue(self.provenance['authoring_working_copy'])
        self.assertFalse(self.provenance['saved_native_source_verified'])
        self.assertFalse(self.provenance['live_cameo_reorganization_verified'])
        self.assertFalse(self.provenance['native_instance_export_verified'])
        self.assertIn('global piston', text)
        self.assertIn('not a universal optical error bound', text)
        self.assertIn('no backreflection, coatings or vector polarization', text)

    def test_authored_source_identity_and_dependency_boundaries(self):
        digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.assertEqual(digest, self.authored['source_model']['sha256'])
        self.assertEqual(digest, self.provenance['source_candidate']['sha256'])
        self.assertEqual({row['library_id'] for row in self.manifest['dependencies']},
                         {'org.radiance.glue.core', 'org.radiance.glue.models.api'})
        for row in self.definitions.values():
            for feature in row['inputs']:
                self.assertFalse(feature.startswith('observed_'))
            self.assertFalse(any('resource_role' in entry for entry in row['inputs'].values()))

    def test_existing_raw_capabilities_are_documented_without_new_hardware_types(self):
        path = ROOT / 'bindings/glue-optics-authored.json'
        manifest = json.loads(path.read_text())['binding']
        rows = {row['native_type']: row for row in manifest['definitions']}
        for feature in ('PointGradient', 'BoundsOnDisk'):
            self.assertEqual(rows['Api::Optics::WavefrontBasis']['non_native_features'][feature]['role'], 'api-signature')
        self.assertEqual(rows['Api::Optics::SpectralResponse']['non_native_features']
                         ['IsAngleInvariantAtPort']['role'], 'api-signature')


if __name__ == '__main__':
    unittest.main()
