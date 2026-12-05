"""Class-graph regressions independent of domain names and native registration."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'python'))
from glue_cameo.structure import check_structure
from glue_cameo.audit import audit_libraries


def definition(name, *, bases=(), native_bases=(), role='model', references=None):
    return dict(sysml_type='Library::'+name, native_type='native::'+name, role=role,
                library='Fixture', semantic_bases=['Library::'+base for base in bases],
                inputs={}, references=references or {},
                source_contract=dict(header=name+'.hpp', sha256='0'*64,
                                     public_bases=['native::'+base for base in native_bases]),
                constructible=role == 'model')


def fixture():
    rows = [definition('Object'), definition('Pose', role='api'),
            definition('Base', bases=('Pose', 'Object'), native_bases=('Pose', 'Object')),
            definition('Stationary', bases=('Base',), native_bases=('Base',)),
            definition('Adapter', bases=('Object',), native_bases=('Object',),
                       references={'unit': dict(name='unit', many=False,
                           contract={'target_type': 'native::Pose'})})]
    manifest = dict(schema='glue-cameo-library-v1', library_id='test.fixture', version='1',
                    core_contract_version='1', sysml_root='Library', dependencies=[], definitions=rows)
    observations = {row['native_type']: row['source_contract']['public_bases'] for row in deepcopy(rows)}
    catalog = dict(model_types=[row['native_type'] for row in rows], models=[
        dict(type_name=row['native_type'], is_constructible=row['constructible'],
             references=([dict(path='unit', target_type='native::Pose')] if row['references'] else []))
        for row in rows])
    provider = dict(owner='native::Adapter', reference='unit', provider='native::Stationary')
    return manifest, observations, catalog, provider


class StructureTests(unittest.TestCase):
    def setUp(self):
        self.manifest, self.observations, self.catalog, self.provider = fixture()

    def check(self, **kwargs):
        return check_structure([self.manifest], **kwargs)

    def codes(self, result):
        return {row['code'] for row in result['issues']}

    def test_complete_actual_chain_and_concrete_provider(self):
        result = self.check(public_bases=self.observations, catalog=self.catalog,
                            reference_fixtures=[self.provider])
        self.assertTrue(result['valid'], result['issues'])
        self.assertTrue(result['independent_public_bases_verified'])
        self.assertEqual(result['instance_exports_verified'], 0)
        self.assertFalse(result['native_initialization_performed'])

    def test_same_members_do_not_hide_a_missing_or_changed_base(self):
        base = self.manifest['definitions'][2]
        for replacement in (['Library::Object'], ['Library::Object', 'Library::Pose']):
            with self.subTest(replacement=replacement):
                base['semantic_bases'] = replacement
                self.assertIn('direct_inheritance_mismatch', self.codes(self.check()))

    def test_missing_cross_library_base_is_rejected(self):
        self.manifest['definitions'].pop(2)
        codes = self.codes(self.check())
        self.assertIn('semantic_base_unmapped', codes)
        self.assertIn('native_base_unmapped', codes)

    def test_independent_observation_detects_self_consistent_but_wrong_metadata(self):
        base = self.manifest['definitions'][2]
        base['semantic_bases'] = ['Library::Object']
        base['source_contract']['public_bases'] = ['native::Object']
        self.assertTrue(self.check()['valid'])
        result = self.check(public_bases=self.observations)
        self.assertIn('declared_public_bases_changed', self.codes(result))
        self.assertIn('direct_inheritance_mismatch', self.codes(result))
        self.assertFalse(result['independent_public_bases_verified'])

    def test_declared_only_check_does_not_claim_independent_source_proof(self):
        result = self.check()
        self.assertTrue(result['valid'])
        self.assertFalse(result['independent_public_bases_verified'])
        del self.observations['native::Object']
        result = self.check(public_bases=self.observations)
        self.assertFalse(result['independent_public_bases_verified'])
        self.assertIn('public_base_observation_missing', self.codes(result))

    def test_namespace_aliases_are_explicit_and_cycles_rejected(self):
        self.manifest['definitions'][3]['source_contract']['public_bases'] = ['::BaseAlias']
        self.assertIn('native_base_unmapped', self.codes(self.check()))
        self.assertTrue(self.check(aliases={'BaseAlias': 'native::Base'})['valid'])
        with self.assertRaisesRegex(ValueError, 'Cyclic native type alias'):
            self.check(aliases={'First': 'Second', 'Second': 'First'})

    def test_nonmodel_base_exclusion_requires_a_reason_and_is_reported(self):
        self.manifest['definitions'][0]['source_contract']['public_bases'] = ['cpp::Helper']
        result = self.check(ignored_native_bases={'cpp::Helper': 'Implementation lifetime helper.'})
        self.assertTrue(result['valid'], result['issues'])
        self.assertEqual(result['ignored_native_bases'], {'cpp::Helper': 'Implementation lifetime helper.'})
        with self.assertRaisesRegex(ValueError, 'explicit reasons'):
            self.check(ignored_native_bases={'cpp::Helper': ''})

    def test_native_reference_target_must_be_a_mapped_definition(self):
        self.manifest['definitions'].pop(1)
        self.assertIn('reference_target_unmapped', self.codes(self.check(catalog=self.catalog)))

    def test_native_reference_contract_drift_is_rejected(self):
        self.catalog['models'][-1]['references'][0]['target_type'] = 'native::Object'
        self.assertIn('reference_target_changed', self.codes(self.check(catalog=self.catalog)))

    def test_abstract_library_does_not_need_a_concrete_provider(self):
        self.manifest['definitions'].pop(3)
        self.assertTrue(self.check(catalog=self.catalog)['valid'])
        result = self.check(catalog=self.catalog, reference_fixtures=[self.provider])
        self.assertIn('fixture_provider_unmapped', self.codes(result))

    def test_explicit_native_scope_detects_omitted_classes_without_existing_edges(self):
        self.manifest['definitions'].pop(3)
        result = self.check(required_native_types=['native::Stationary'])
        self.assertIn('required_native_type_unmapped', self.codes(result))
        self.assertEqual(result['required_native_types_checked'], 1)

    def test_fixture_rejects_unrelated_or_abstract_provider(self):
        self.provider['provider'] = 'native::Object'
        self.assertIn('fixture_provider_incompatible', self.codes(
            self.check(catalog=self.catalog, reference_fixtures=[self.provider])))
        self.provider['provider'] = 'native::Pose'
        self.assertIn('fixture_provider_not_concrete', self.codes(
            self.check(catalog=self.catalog, reference_fixtures=[self.provider])))

    def test_inheritance_cycle_is_reported_without_recursive_reference_failure(self):
        self.manifest['definitions'][0]['semantic_bases'] = ['Library::Stationary']
        result = self.check(catalog=self.catalog)
        self.assertIn('inheritance_cycle', self.codes(result))


class IntegratedStructureAuditTests(unittest.TestCase):
    def setUp(self):
        self.manifest, self.observations, self.catalog, self.provider = fixture()
        self.catalog['core_version'] = '1'
        for row in self.catalog['models']:
            row.update(library='Fixture', inputs=[])
            for reference in row['references']:
                reference.update(required=False, is_collection=False)
        self.snapshot = dict(schema='glue-cameo-semantic-snapshot-v1', libraries=[dict(
            library_id=self.manifest['library_id'], version='1', element_id='library-id',
            classification='glue', definitions=[dict(
                sysml_type=row['sysml_type'], element_id=row['sysml_type'],
                bases=row.get('semantic_bases', [])[:], features=list(row['references']),
                used_in_composition=False) for row in self.manifest['definitions']])])

    def test_normal_audit_checks_structure_and_retains_proof_boundary(self):
        result = audit_libraries([self.manifest], self.catalog, snapshot=self.snapshot)
        self.assertTrue(result['valid'], result['issues'])
        self.assertTrue(result['structural_contract']['valid'])
        self.assertFalse(result['structural_contract']['independent_public_bases_verified'])
        self.assertEqual(result['instance_exports_verified'], 0)

    def test_structural_failure_marks_definition_and_library_incompatible(self):
        self.manifest['definitions'][2]['semantic_bases'].reverse()
        result = audit_libraries([self.manifest], self.catalog)
        self.assertFalse(result['valid'])
        definition = next(row for row in result['definitions'] if row['sysml_type'] == 'Library::Base')
        self.assertEqual(definition['contract_status'], 'incompatible')
        self.assertEqual(result['libraries'][0]['status'], 'incompatible')
        self.assertIn('direct_inheritance_mismatch', {row['code'] for row in result['issues']})

    def test_saved_semantic_bases_are_checked_even_when_features_are_unchanged(self):
        base = self.snapshot['libraries'][0]['definitions'][2]
        base['bases'].reverse()
        result = audit_libraries([self.manifest], self.catalog, snapshot=self.snapshot)
        self.assertFalse(result['valid'])
        issue = next(row for row in result['issues'] if row['code'] == 'semantic_inheritance_changed')
        self.assertEqual(issue['element_id'], 'Library::Base')
        self.assertEqual(issue['expected'], ['Library::Pose', 'Library::Object'])
        self.assertEqual(issue['actual'], ['Library::Object', 'Library::Pose'])

    def test_implicit_standard_sysml_bases_are_not_native_base_classes(self):
        for row in self.snapshot['libraries'][0]['definitions']:
            row['bases'].append('Parts::Part')
        result = audit_libraries([self.manifest], self.catalog, snapshot=self.snapshot)
        self.assertTrue(result['valid'], result['issues'])

    def test_unloaded_consumer_contracts_do_not_block_a_core_only_project(self):
        unused = deepcopy(self.manifest)
        unused.update(library_id='test.unloaded', sysml_root='Unloaded', definitions=[
            dict(sysml_type='Unloaded::Component', native_type='unloaded::Component',
                 role='model', library='Unloaded', inputs={}, references={},
                 semantic_bases=['Unloaded::UnavailableBase'])])
        result = audit_libraries([self.manifest, unused], self.catalog, snapshot=self.snapshot)
        self.assertTrue(result['valid'], result['issues'])
        self.assertEqual(result['structural_contract']['definitions_checked'], 5)
        result = audit_libraries([self.manifest, unused], self.catalog)
        self.assertFalse(result['valid'])
        self.assertIn('semantic_base_unmapped', {row['code'] for row in result['issues']})

    def test_independent_observations_and_requested_inventory_reach_audit_result(self):
        result = audit_libraries([self.manifest], self.catalog, public_bases=self.observations,
                                 reference_fixtures=[self.provider], required_native_types=['native::Stationary'])
        self.assertTrue(result['valid'], result['issues'])
        self.assertTrue(result['structural_contract']['independent_public_bases_verified'])
        result = audit_libraries([self.manifest], self.catalog, required_native_types=['native::Missing'])
        self.assertFalse(result['valid'])
        self.assertIn('required_native_type_unmapped', {row['code'] for row in result['issues']})

    def test_cli_uses_structural_checker_without_pythonpath_or_cwd_imports(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = {}
            for name, value in [('manifest', self.manifest), ('catalog', self.catalog),
                                ('public-bases', self.observations)]:
                paths[name] = root/(name+'.json')
                paths[name].write_text(json.dumps(value))
            command = [sys.executable, '-I', str(ROOT/'python/glue_cameo/audit.py')]
            for name, path in paths.items():
                command += ['--'+name, str(path)]
            completed = subprocess.run(command, cwd=root, capture_output=True, text=True, check=True)
            result = json.loads(completed.stdout)
            self.assertTrue(result['structural_contract']['independent_public_bases_verified'])
            self.manifest['definitions'][2]['semantic_bases'].reverse()
            paths['manifest'].write_text(json.dumps(self.manifest))
            completed = subprocess.run(command, cwd=root, capture_output=True, text=True)
            self.assertEqual(completed.returncode, 1)
            result = json.loads(completed.stdout)
            self.assertIn('direct_inheritance_mismatch', {row['code'] for row in result['issues']})


if __name__ == '__main__':
    unittest.main()
