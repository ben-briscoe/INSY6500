"""Models provider inheritance/reference closure, not a live Cameo import test."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'python'))
from glue_cameo.audit import audit_libraries, resolve_definition_bindings, validate_manifest


class ModelsCatalogTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT/'bindings/glue-models-api.json').read_text())
        self.core = json.loads((ROOT/'bindings/glue-core.json').read_text())
        self.definitions = {entry['native_type']: entry for entry in self.manifest['definitions']}
        self.by_name = {entry['sysml_type']: entry for manifest in [self.core, self.manifest]
                        for entry in manifest['definitions']}
        self.text = (ROOT/'library/GlueModels.sysml').read_text()

    def test_package_owns_real_models_types_without_replacing_native_class_identity(self):
        validate_manifest(self.manifest)
        self.assertEqual(self.manifest['sysml_root'], 'gluemodels')
        self.assertTrue(self.text.startswith('package gluemodels {'))
        self.assertTrue(all(entry['sysml_type'].startswith('gluemodels::')
                            for entry in self.manifest['definitions']))
        for native in ['glue::models::platform::Stationary', 'glue::models::sensor::SimpleIr',
                       'glue::models::sensor::GeometricSensor']:
            self.assertEqual(self.definitions[native]['role'], 'model')
            self.assertTrue(self.definitions[native]['constructible'])

    def test_actual_platform_inheritance_and_inputs_are_not_flattened_into_a_fake_provider(self):
        base = self.definitions['glue::models::platform::Base']
        stationary = self.definitions['glue::models::platform::Stationary']
        self.assertEqual(base['semantic_bases'], ['gluemodels::Api::platform::ModelsPlatformApi',
                                                  'GlueCore::OrderObject'])
        self.assertEqual(stationary['semantic_bases'], ['gluemodels::Platform::Base'])
        self.assertEqual(stationary['source_contract']['public_bases'],
                         ['glue::models::platform::Base'])
        inputs = resolve_definition_bindings(stationary, self.by_name, 'inputs')
        for name in ('refLLA', 'position', 'orientation', 'frame', 'geometry.file', 'rate'):
            self.assertEqual(inputs[name]['path'], name)
        self.assertEqual(inputs['position']['units'], 'm')
        self.assertEqual(inputs['orientation']['units'], 'rad')
        self.assertEqual(inputs['geometry.file']['resource_role'], 'prescription')
        body = self.text.split('part def Stationary ', 1)[1].split('part def ConstantMotion ', 1)[0]
        self.assertNotIn('attribute refLLA', body)
        self.assertNotIn('attribute rate', body)

    def test_sensor_implementations_specialize_real_interfaces_and_reference_platforms(self):
        camera = self.definitions['glue::models::sensor::SimpleIr']
        tracks = self.definitions['glue::models::sensor::GeometricSensor']
        self.assertEqual(camera['semantic_bases'], ['gluemodels::Api::sensor::ModelsCameraApi',
                                                    'GlueCore::OrderObject'])
        self.assertEqual(tracks['semantic_bases'], ['gluemodels::Api::sensor::ModelsTrackSensorApi',
                                                    'GlueCore::OrderObject'])
        self.assertEqual(camera['references']['platform']['contract']['target_type'],
                         'glue::models::api::Platform')
        self.assertNotIn('gluemodels::Api::platform::ModelsPlatformApi', camera['semantic_bases'])
        self.assertTrue(camera['references']['frameEffects']['many'])
        self.assertIn('ref part platform : gluemodels::Api::platform::ModelsPlatformApi[1]', self.text)

    def test_declared_reference_closure_has_real_native_targets_and_concrete_required_providers(self):
        for entry in self.manifest['definitions']:
            for reference in entry['references'].values():
                self.assertIn(reference['contract']['target_type'], self.definitions)
        for native in ('glue::models::environment::SceneInfo', 'glue::models::common::FOVBounds',
                       'glue::models::sensor::MLRRNoiseAER'):
            self.assertTrue(self.definitions[native]['constructible'])
        relative = self.definitions['glue::models::platform::Relative']
        self.assertEqual(relative['references']['relObj']['contract']['target_type'],
                         'glue::models::platform::Base')
        relgeo = self.definitions['glue::models::platform::RelGeo']
        self.assertIn('gluemodels::Api::environment::ModelsRelGeoApi', relgeo['semantic_bases'])

    def test_raw_apis_remain_nonconstructible_and_method_descriptions_are_not_inputs(self):
        for entry in self.manifest['definitions']:
            if entry['role'] == 'api':
                self.assertFalse(entry['constructible'])
                self.assertFalse(entry['inputs'])
                self.assertFalse(entry['references'])
                self.assertNotIn('native_registration', entry)
                for feature in entry.get('non_native_features', {}).values():
                    self.assertEqual(feature['role'], 'api-signature')
        self.assertIn('action GetPosECEF', self.text)
        self.assertIn('action GetMeasuredTracksECEF', self.text)
        self.assertIn('action ApplyFrameEffect', self.text)

    def test_source_and_authored_metadata_preserve_the_selected_dependency_identity(self):
        authored = json.loads((ROOT/'bindings/glue-models-api-authored.json').read_text())
        provenance = json.loads((ROOT/'library/GlueModels.provenance.json').read_text())
        digest = hashlib.sha256(self.text.encode()).hexdigest()
        self.assertEqual(authored['binding'], self.manifest)
        self.assertEqual(authored['source_model']['sha256'], digest)
        self.assertEqual(provenance['source_candidate']['sha256'], digest)
        self.assertEqual(provenance['models_version'], '2026.11.0')
        self.assertFalse(provenance['saved_native_source_verified'])

    def test_selected_native_constructor_catalog_matches_every_declared_input_and_reference(self):
        cli = os.environ.get('GLUE_CAMEO_MODELS_CONFIG_CLI')
        library_path = os.environ.get('GLUE_CAMEO_MODELS_LIBRARY_DIR')
        if not cli or not library_path:
            self.skipTest('Explicit selected Core CLI and Models library directory not configured')
        result = subprocess.run([cli, 'catalog', '--library-path', library_path,
                                 '--load-library', 'Platform', '--load-library', 'Sensor',
                                 '--load-library', 'Environment'],
                                capture_output=True, text=True, check=True, timeout=30)
        catalog = json.loads(result.stdout)
        report = audit_libraries([self.core, self.manifest], catalog)
        self.assertTrue(report['valid'], report['issues'])
        native = {entry['type_name']: entry for entry in catalog['models']}
        for entry in self.manifest['definitions']:
            if entry['role'] != 'model':
                continue
            schema = native[entry['native_type']]
            for kind, field in (('inputs', 'path'), ('references', 'name')):
                resolved = resolve_definition_bindings(entry, self.by_name, kind)
                self.assertEqual({value[field] for value in resolved.values()},
                                 {value['path'] for value in schema[kind]}, entry['native_type'])


if __name__ == '__main__':
    unittest.main()
