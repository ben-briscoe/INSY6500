"""Source/header ownership checks, not a SysML parser or native model editor."""

import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = ROOT.parents[1]


class SourceOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.ownership = json.loads((ROOT / 'library/source-ownership.json').read_text())
        manifests = [json.loads((ROOT / 'bindings' / (name + '.json')).read_text())
                     for name in ('glue-core', 'glue-optics', 'glue-models-api', 'adaptive-optics-study')]
        self.definitions = {row['native_type']: row for manifest in manifests
                            for row in manifest['definitions'] if row['native_type']}

    def test_cpp_headers_and_actual_targets_define_package_ownership(self):
        for row in self.ownership['definitions']:
            if not row['native_type']:
                continue
            definition = self.definitions[row['native_type']]
            header = definition['source_contract']['header']
            provider = definition['library']
            if header.startswith('../models/'):
                expected = 'gluemodels::' + row['owning_cmake_target'] + '::'
            elif header.startswith('src/glue/models/api/optics/'):
                expected = 'glueoptics::OpticsApi::'
            elif header.startswith('src/glue/models/optics/'):
                expected = 'glueoptics::' + ('OpticsCuda' if provider == 'OpticsCuda' else 'Optics') + '::'
            elif header.startswith('src/glue/optics/integrations/models/'):
                expected = 'glueoptics::glue_optics_models::'
            elif header.startswith('src/glue/optics/integrations/wave/'):
                directory = header.split('src/glue/optics/integrations/wave/', 1)[1].rsplit('/', 1)[0]
                expected = 'glueoptics::glue_optics_wave_bridge::' + directory.replace('/', '::') + '::'
            else:
                self.assertTrue(header.startswith('src/glue/optics/'), header)
                directory = header.split('src/glue/optics/', 1)[1].rsplit('/', 1)[0]
                expected = 'glueoptics::glue_optics::' + directory.replace('/', '::') + '::'
            with self.subTest(native_type=row['native_type']):
                self.assertTrue(definition['sysml_type'].startswith(expected), definition['sysml_type'])
                self.assertEqual(definition['native_type'], row['native_type'])
                self.assertEqual(definition['library'], row['native_library'])
        cmake = (REPOSITORY / 'cmake/AdaptiveOpticsWave.cmake').read_text()
        self.assertIn('add_library(OpticsApi INTERFACE)', cmake)
        self.assertIn('add_library(glue::WaveOptics ALIAS Optics)', cmake)
        self.assertIn('add_library(glue::WaveOpticsCuda ALIAS OpticsCuda)', cmake)
        for file, target in [('src/glue/optics/CMakeLists.txt', 'glue_optics'),
                             ('src/glue/optics/integrations/models/CMakeLists.txt', 'glue_optics_models'),
                             ('src/glue/optics/integrations/wave/CMakeLists.txt', 'glue_optics_wave_bridge')]:
            self.assertIn(target, (REPOSITORY / file).read_text())

    def test_current_native_contracts_match_their_fingerprints(self):
        for row in self.ownership['definitions']:
            if not row['native_type']:
                continue
            definition = self.definitions[row['native_type']]
            contract = {key: definition.get(key) for key in
                        ('native_type', 'library', 'role', 'constructible', 'semantic_bases', 'source_contract', 'inputs', 'references',
                         'absent_inputs', 'excluded_inputs', 'excluded_references')}
            digest = hashlib.sha256(json.dumps(contract, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            self.assertEqual(digest, row['current_contract_sha256'], row['native_type'])

    def test_study_only_contains_non_native_support_and_concrete_configurations(self):
        study = json.loads((ROOT / 'bindings/adaptive-optics-study.json').read_text())
        self.assertEqual(len(study['definitions']), 25)
        self.assertTrue(all(row['native_type'] is None for row in study['definitions']))
        self.assertEqual({row['role'] for row in study['definitions']},
                         {'resource', 'transparent-assembly', 'display-interface'})
        text = (ROOT / 'library/AdaptiveOpticsStudy.sysml').read_text()
        self.assertIn('package Configurations {', text)
        self.assertNotIn("package 'Optics Components'", text)
        self.assertNotIn('package AdaptiveOpticsExecutionCandidates', text)
        optics = json.loads((ROOT / 'bindings/glue-optics.json').read_text())
        mapping = [row for row in optics['definitions']
                   if row['sysml_type'] == 'glueoptics::OpticsApi::AlignedThermalMapping']
        self.assertEqual(len(mapping), 1)
        self.assertIsNone(mapping[0]['native_type'])
        self.assertFalse(any(row['sysml_type'].endswith('::AlignedThermalMapping')
                             for row in study['definitions']))
        for name in ('GlueOptics', 'GlueModels', 'AdaptiveOpticsStudy'):
            source = ROOT / 'library' / (name + '.sysml')
            provenance = json.loads(source.with_suffix('.provenance.json').read_text())
            self.assertEqual(provenance['source_candidate']['sha256'], hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertFalse(provenance['saved_native_source_verified'])
        core = json.loads((ROOT / 'bindings/glue-core.json').read_text())
        self.assertEqual(len(core['definitions']), 11)
        self.assertTrue(all(row['sysml_type'].startswith('GlueCore::')
                            and row['sysml_type'].count('::') == 1 for row in core['definitions']))


if __name__ == '__main__':
    unittest.main()
