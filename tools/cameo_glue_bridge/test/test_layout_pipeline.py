"""Generic package/worker proofs; fake native outputs never claim optical fidelity."""
from copy import deepcopy
from dataclasses import dataclass
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from cameo_glue_bridge.contracts import atomic_json, identity, read_json, sealed, sha, validate_campaign
from cameo_glue_bridge.console import Console
from cameo_glue_bridge.layout import encode_value, load_layout, materialize, pointer, xml_bytes
from cameo_glue_bridge.layout_campaign import prepare
from cameo_glue_bridge.layout_sampling import sample_study
from cameo_glue_bridge.layout_worker import run, verify_archive
from cameo_glue_bridge.remote import Catalog


def fixture(root):
    root = Path(root)
    for name in ['package', 'requests', 'scratch', 'archive', 'catalog', 'socket', 'release/models', 'release/bin', 'python/optics_experiments']:
        (root/name).mkdir(parents=True, mode=0o700)
    package = root/'package'; (package/'model.sysml').write_text('package ArbitraryStudy {}\n')
    layouts = []
    for name in ['three-station-bench', 'other-bench']:
        directory = package/name; directory.mkdir()
        xml = ET.Element('RSIM')
        for object_name, values in [('Air', {'strength': '1', 'seed': '0'}), ('Instrument', {'bias': '0', 'seed': '0'}), ('Controller', {'gain': '.2'}), ('Executor', {'seed': '0'})]:
            obj = ET.SubElement(xml, 'simobj', dict(name=object_name, type='Fixture::'+object_name))
            inputs = ET.SubElement(obj, 'inputs')
            for key, value in values.items(): ET.SubElement(inputs, key).text = value
        (directory/'template.xml').write_bytes(xml_bytes(xml))
        atomic_json(directory/'unit.json', dict(bias=2.5))
        targets = {key: dict(selector=".//simobj[@name='"+obj+"']/inputs/"+value, value_type=kind)
                   for key, obj, value, kind in [('strength', 'Air', 'strength', 'real'), ('medium-seed', 'Air', 'seed', 'integer'),
                        ('bias', 'Instrument', 'bias', 'real'), ('detector-seed', 'Instrument', 'seed', 'integer'),
                        ('gain', 'Controller', 'gain', 'real'), ('executor-seed', 'Executor', 'seed', 'integer')]}
        targets['strength']['unit'] = 'm'
        layout = dict(schema='glue-layout-v1', layout_id=name, sysml_root='ArbitraryStudy::'+name,
            template=dict(path='template.xml', sha256=sha(directory/'template.xml')), targets=targets,
            assets=[dict(id='unit', path='unit.json', sha256=sha(directory/'unit.json'), version='1',
                         bindings=[dict(target='bias', pointer='/bias')])],
            medium_seeds=[dict(region_id='physical-region', layer_id='layer-1', target='medium-seed')],
            detector_seeds=[dict(unit_id='physical-instrument', target='detector-seed')], executor_seed_target='executor-seed',
            final_configuration=dict(glob='*.xml'))
        atomic_json(directory/'layout.json', layout)
        layouts.append(dict(path=name+'/layout.json', sha256=sha(directory/'layout.json')))
    definition = dict(schema='glue-study-v1', study_id='generic-test',
        model=dict(path='model.sysml', source_sha256=sha(package/'model.sysml'), element='ArbitraryStudy::Experiment'),
        layouts=layouts, sampling=dict(method='lhs', seed='43', samples=4, replicates=2),
        parameters=[dict(id='weather', scope='environment', unit='m', distribution='loguniform', minimum=.01, maximum=1.,
                         targets={name: ['strength'] for name in ['three-station-bench', 'other-bench']}),
                    dict(id='adjustment', scope='system', distribution='uniform', minimum=.1, maximum=.3,
                         targets={name: ['gain'] for name in ['three-station-bench', 'other-bench']})])
    atomic_json(package/'study.json', definition)
    release = root/'release'; (release/'models/Fixture.so').write_bytes(b'fixture-library')
    (release/'bin/gluecli').write_text('#!/bin/sh\nexit 0\n'); (release/'bin/gluecli').chmod(0o700)
    manifest = dict(closure_identity='a'*64, launcher_sha256=sha(release/'bin/gluecli'),
                    files=[dict(destination='models/Fixture.so', sha256=sha(release/'models/Fixture.so'))])
    atomic_json(release/'native-bundle.json', manifest)
    (release/'SHA256SUMS').write_text(sha(release/'bin/gluecli')+'  bin/gluecli\n'+sha(release/'models/Fixture.so')+'  models/Fixture.so\n')
    python = root/'python'; atomic_json(python/'manifest.json', dict(files={}))
    worker = Path(__file__).resolve().parents[1]/'cameo_glue_bridge/layout_worker.py'
    native = dict(path=str(release), closure_identity='a'*64, manifest_sha256=sha(release/'native-bundle.json'), checksums_sha256=sha(release/'SHA256SUMS'))
    py = dict(path=str(python), manifest_sha256=sha(python/'manifest.json'))
    policy = sealed(dict(schema='cameo-glue-deployment-v1', campaign_root=str(root/'catalog'), request_root=str(root/'requests'),
        scratch_root=str(root/'scratch'), archive_root=str(root/'archive'), worker_path=str(worker), worker_sha256=sha(worker),
        python_executable='/usr/bin/python3', max_jobs=1000, max_array_tasks=100, max_concurrent_jobs=4, max_cpus_per_task=8,
        max_memory_mb=64000, max_time_s=3600, max_output_bytes=10000000, partitions=['all'], allowed_gpu_names=['A30'],
        allowed_backends=['cpu', 'cuda'], gpu_scheduler_verified=False, approved_releases=[native], approved_python=[py]))
    policy.pop('identity')
    policy['bridge_sources'] = {p.name: sha(p) for p in worker.parent.glob('*.py')}
    policy = sealed(policy)
    resources = dict(partition='all', max_concurrent_jobs=2, cpus_per_task=1, memory_mb=2000, time_limit_s=300, gpus_per_task=0)
    profile = dict(schema='cameo-glue-client-v1', host='cluster.test', user='test-user', port=22, control_path=str(root/'socket/control'),
        remote_python='/usr/bin/python3', remote_module_root='/remote/bridge', remote_policy='/remote/policy.json', deployment=policy,
        layout_runtime=dict(backend='cpu', release=native, python=py, resources=resources, caps=dict(timeout_s=10, max_output_bytes=10000000)))
    return package/'study.json', definition, profile


@dataclass
class Result:
    directory: str
    execution_status: str = 'complete'


class NativeFixture:
    calls = 0
    write_final = True
    visible_devices = None

    def __init__(self, *args, **kwargs): pass

    def run(self, configuration, directory, **kwargs):
        type(self).visible_devices = os.environ.get('CUDA_VISIBLE_DEVICES')
        type(self).calls += 1
        output = Path(directory)/'attempt-0001'; output.mkdir(parents=True)
        (output/'bench.xml').write_bytes(xml_bytes(configuration))
        if self.write_final: (output/'Executor.xml').write_bytes(xml_bytes(configuration))
        return Result(str(output))


class LayoutPipelineTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(); self.root = Path(self.temporary.name)
        self.study, self.definition, self.profile = fixture(self.root)
        NativeFixture.calls = 0; NativeFixture.write_final = True

    def tearDown(self): self.temporary.cleanup()

    def prepared(self):
        result = prepare(self.study, self.profile, self.root/'prepared')
        destination = Path(result['campaign']['input_bundle']['path'])
        shutil.copytree(result['input_directory'], destination)
        return result

    def test_generic_lhs_and_shared_seeds_ignore_layout_selection_source_comments_and_order(self):
        plan = sample_study(self.study)
        self.assertEqual(plan['native_cases'], 16)
        for first, second in zip(plan['rows'][::2], plan['rows'][1::2]):
            self.assertEqual(first['scenario_id'], second['scenario_id'])
            self.assertEqual(first['medium_seeds'], second['medium_seeds'])
            self.assertEqual(first['detector_seeds'], second['detector_seeds'])
        changed = deepcopy(self.definition); changed['layouts'] = changed['layouts'][1:]
        changed['parameters'].reverse()
        (self.study.parent/'model.sysml').write_text('package ArbitraryStudy { /* new presentation */ }')
        changed['model']['source_sha256'] = sha(self.study.parent/'model.sysml')
        after = sample_study(self.study, definition=changed)
        self.assertEqual([r['medium_seeds'] for r in after['rows']], [r['medium_seeds'] for r in plan['rows'][1::2]])
        self.assertEqual([r['parameters'] for r in after['rows']], [r['parameters'] for r in plan['rows'][1::2]])

    def test_grid_random_explicit_and_budget(self):
        for method in ['grid', 'random', 'explicit']:
            study = deepcopy(self.definition); study['sampling']['method'] = method
            if method == 'explicit': study['sampling']['rows'] = [dict(weather=.5, adjustment=.2)]
            result = sample_study(self.study, definition=study)
            self.assertTrue(result['rows'])
        with self.assertRaises(ValueError): sample_study(self.study, maximum_cases=2)
        self.assertEqual(encode_value([1., 2.5], 'real_array'), '{1,2.5}')
        self.assertEqual(encode_value(['near pupil', 'far pupil'], 'string_array'), '{near pupil,far pupil}')
        explicit = deepcopy(self.definition)
        explicit['sampling'].update(method='explicit', rows=[dict(parameters=dict(weather=.5, adjustment=.2),
            overrides={name: dict(strength=.4) for name in ['three-station-bench', 'other-bench']})])
        explicit['parameters'][0]['targets'] = {name: [] for name in ['three-station-bench', 'other-bench']}
        row = sample_study(self.study, definition=explicit)['rows'][0]
        self.assertEqual(row['parameters']['weather'], .5)
        self.assertEqual(row['overrides']['strength'], .4)
        self.assertIn('weather', row['not_applied_parameters'])
        self.assertEqual(row['explicit_override_provenance']['status'], 'unverified-explicit-values')

    def test_asset_changes_ambiguous_targets_and_parameter_seed_overrides_are_rejected(self):
        with self.assertRaises(ValueError): pointer(dict(response=[1,2]), '/response/-1')
        layout = self.study.parent/'three-station-bench/layout.json'
        original = read_json(layout); bad = deepcopy(original)
        bad['targets']['strength']['selector'] = './/simobj/inputs/seed'
        atomic_json(layout, bad)
        with self.assertRaises(ValueError): load_layout(layout)
        atomic_json(layout, original)
        definition = deepcopy(self.definition)
        definition['parameters'][1]['targets']['three-station-bench'] = ['medium-seed']
        with self.assertRaises(ValueError): sample_study(self.study, definition=definition)
        (layout.parent/'unit.json').write_text('{"bias":99}')
        with self.assertRaises(ValueError): load_layout(layout)

    def test_prepare_stages_templates_once_and_one_explicit_row_table(self):
        result = self.prepared(); inputs = Path(result['input_directory'])
        self.assertEqual(len(list(inputs.rglob('*.xml'))), 1)  # identical templates deduplicate
        self.assertTrue((inputs/'rows.jsonl').is_file())
        self.assertFalse((inputs/'configurations').exists())
        validate_campaign(result['campaign'], self.profile['deployment'])
        catalog = Catalog(self.profile['deployment'], run_command=lambda args: '451\n' if args[0]=='sbatch' else '')
        catalog.register(result['campaign'])
        reopened = Catalog(self.profile['deployment'], run_command=catalog.run_command)
        self.assertEqual(reopened.list()['campaigns'][0]['native_cases'], 16)
        reopened.submit(result['campaign']['identity'])
        state = read_json(reopened.directory(result['campaign']['identity'])/'submissions.json')
        self.assertFalse(any(a.startswith('--gres') for a in state['chunks']['0']['argv']))

    def test_worker_materializes_inline_calibration_archives_glue_output_and_cleans_only_success(self):
        result = self.prepared(); request = result['campaign']['jobs'][0]['request']
        with patch.dict(os.environ, {'CUDA_VISIBLE_DEVICES':'0'}):
            outcome = run(request, self.profile['deployment'], runner_factory=NativeFixture)
            self.assertEqual(os.environ['CUDA_VISIBLE_DEVICES'], '0')
        self.assertEqual(NativeFixture.visible_devices, '')
        self.assertEqual(outcome['receipt']['execution_status'], 'complete')
        archive = Path(outcome['archive'])
        self.assertTrue((archive/'input/realized.xml').is_file())
        final = archive/outcome['receipt']['final_configuration']['path']
        self.assertTrue(final.is_file())
        self.assertIn(b'<bias>2.5</bias>', final.read_bytes())
        self.assertFalse(list((self.root/'scratch').iterdir()))
        run(request, self.profile['deployment'], runner_factory=NativeFixture)
        self.assertEqual(NativeFixture.calls, 1)
        final.write_text('changed')
        with self.assertRaises(ValueError): verify_archive(archive, identity(request))

    def test_input_copy_does_not_satisfy_final_config_and_failed_stageout_retains_scratch(self):
        result = self.prepared(); jobs = result['campaign']['jobs']
        NativeFixture.write_final = False
        failed = run(jobs[0]['request'], self.profile['deployment'], runner_factory=NativeFixture)
        self.assertEqual(failed['receipt']['execution_status'], 'worker-error')
        self.assertTrue(list((self.root/'scratch').iterdir()))
        NativeFixture.write_final = True
        with patch('cameo_glue_bridge.layout_worker.shutil.copytree', side_effect=OSError('archive unavailable')):
            with self.assertRaises(OSError): run(jobs[1]['request'], self.profile['deployment'], runner_factory=NativeFixture)
        self.assertEqual(len(list((self.root/'scratch').iterdir())), 2)

    def test_output_beyond_estimate_completes_and_is_verified_before_cleanup(self):
        estimate = 64*1024
        self.profile['layout_runtime']['caps']['max_output_bytes'] = estimate
        result = self.prepared(); request = result['campaign']['jobs'][0]['request']

        class RecordingFixture(NativeFixture):
            def run(self, configuration, directory, **kwargs):
                result = super().run(configuration, directory, **kwargs)
                (Path(result.directory)/'recording.bin').write_bytes(b'optical samples\n'*estimate)
                time.sleep(.35)  # Cross the former monitor interval with output above the estimate.
                return result

        outcome = run(request, self.profile['deployment'], runner_factory=RecordingFixture)
        archive = Path(outcome['archive']); receipt = verify_archive(archive, identity(request))
        self.assertEqual(receipt['execution_status'], 'complete')
        self.assertEqual(receipt['output_size_estimate_bytes'], estimate)
        self.assertGreater(receipt['archived_payload_bytes'], estimate)
        self.assertEqual(receipt['archived_payload_bytes'], sum(v['bytes'] for v in receipt['files'].values()))
        recording = archive/'output/attempt-0001/recording.bin'
        self.assertEqual(recording.read_bytes(), b'optical samples\n'*estimate)
        self.assertFalse(list((self.root/'scratch').iterdir()))

    def test_output_estimate_does_not_refuse_a_run_with_sufficient_actual_space(self):
        self.profile['layout_runtime']['caps']['max_output_bytes'] = 10**12
        result = self.prepared(); request = result['campaign']['jobs'][0]['request']
        self.assertGreater(request['caps']['max_output_bytes'], self.profile['deployment']['max_output_bytes'])
        usage = shutil._ntuple_diskusage(64*1024**2, 32*1024**2, 32*1024**2)
        with patch('cameo_glue_bridge.layout_worker.shutil.disk_usage', return_value=usage):
            outcome = run(request, self.profile['deployment'], runner_factory=NativeFixture)
        self.assertEqual(outcome['receipt']['execution_status'], 'complete')

    def test_actual_storage_shortage_still_refuses_execution(self):
        result = self.prepared(); request = result['campaign']['jobs'][0]['request']
        usage = shutil._ntuple_diskusage(32*1024**2, 31*1024**2, 1024**2)
        with patch('cameo_glue_bridge.layout_worker.shutil.disk_usage', return_value=usage):
            with self.assertRaisesRegex(ValueError, 'actual scratch/archive free space'):
                run(request, self.profile['deployment'], runner_factory=NativeFixture)
        self.assertEqual(NativeFixture.calls, 0)

    def test_editor_creates_edits_validates_and_previews_portable_definition(self):
        state = self.root/'ui'; state.mkdir(mode=0o700)
        class Client: pass
        console = Console(self.profile, state, client=Client())
        output = self.study.parent/'new-study.json'
        value = console.operation('generic-save', dict(path=str(output), definition=self.definition))
        self.assertEqual(value['status'], 'saved')
        self.assertEqual(console.operation('generic-load', dict(path=str(output)))['definition'], self.definition)
        preview = console.operation('generic-preview', dict(path=str(output), definition=self.definition))
        self.assertEqual(preview['native_cases'], 16)
        malformed = deepcopy(self.definition); malformed['sampling']['method'] = 'eval'
        with self.assertRaises(ValueError): console.operation('generic-save', dict(path=str(output), definition=malformed))


if __name__ == '__main__': unittest.main()
