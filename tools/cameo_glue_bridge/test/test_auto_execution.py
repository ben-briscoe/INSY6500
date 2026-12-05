"""Compute-choice mechanics, exact claims and archive provenance; no real optics."""
from copy import deepcopy
import os
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from cameo_glue_bridge.contracts import atomic_json, identity, read_json, sealed, sha
from cameo_glue_bridge.execution import resolve_request, validate_execution
from cameo_glue_bridge.layout import load_layout, materialize, parse_xml, xml_bytes
from cameo_glue_bridge.layout_campaign import prepare
from cameo_glue_bridge.layout_worker import run as native_run
from cameo_glue_bridge.remote import Catalog, admit_gpu
from cameo_glue_bridge.retrieval import export_plan
from test_layout_pipeline import fixture, NativeFixture


class AutoExecutionTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(); self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.study, self.definition, self.profile = fixture(self.root)
        for reference in self.definition['layouts']:
            path = self.study.parent/reference['path']; layout = read_json(path)
            template = path.parent/'template.xml'; xml = parse_xml(template.read_bytes())
            section = ET.Element('libraries'); ET.SubElement(section, 'library').text = 'Fixture'
            xml.insert(0, section); ET.SubElement(xml, 'simobj', name='Compute', type='Fixture::Cpu')
            template.write_bytes(xml_bytes(xml)); layout['template']['sha256'] = sha(template)
            layout['targets']['compute-kind'] = dict(selector=".//simobj[@name='Compute']", attribute='type',
                                                     value_type='string', execution_only=True)
            layout['execution_backends'] = dict(cpu=dict(overrides={'compute-kind': 'Fixture::Cpu'}),
                cuda=dict(overrides={'compute-kind': 'Fixture::Cuda'}, libraries=['FixtureCuda'],
                          minimum_gpu_memory_mb=22000, allowed_gpu_names=['A30']))
            atomic_json(path, layout); reference['sha256'] = sha(path)
        self.definition['sampling'].update(samples=1, replicates=1)
        atomic_json(self.study, self.definition)
        release = self.root/'release'
        plugin = release/'models/libFixtureCuda.so'; plugin.write_bytes(b'fake-cuda-plugin')
        manifest = read_json(release/'native-bundle.json')
        manifest['files'].append(dict(destination='models/libFixtureCuda.so', sha256=sha(plugin)))
        atomic_json(release/'native-bundle.json', manifest)
        with (release/'SHA256SUMS').open('a') as out:
            out.write(sha(plugin)+'  models/libFixtureCuda.so\n')
        native = self.profile['layout_runtime']['release']
        native.update(manifest_sha256=sha(release/'native-bundle.json'), checksums_sha256=sha(release/'SHA256SUMS'))
        policy = deepcopy(self.profile['deployment']); policy.pop('identity')
        policy.update(approved_releases=[deepcopy(native)], gpu_scheduler_verified=True,
                      allowed_gpu_names=['A30', 'M6000'], approved_nodes=['cpu-node', 'gpu-node', 'small-node'])
        self.profile['deployment'] = sealed(policy)
        cpu = dict(self.profile['layout_runtime']['resources'], nodes=['cpu-node'], nice=10000)
        gpu = dict(cpu, nodes=['gpu-node'], gpus_per_task=1, minimum_gpu_memory_mb=22000,
                   gpu_type='a30', max_concurrent_jobs=1)
        small = dict(gpu, nodes=['small-node'], minimum_gpu_memory_mb=4000, gpu_type='m6000')
        pools = [dict(id='cpu', backend='cpu', resources=cpu, max_pending_jobs=1, max_running_jobs=2),
                 dict(id='a30', backend='cuda', resources=gpu, allowed_gpu_names=['A30'],
                      max_pending_jobs=1, max_running_jobs=1),
                 dict(id='small', backend='cuda', resources=small, allowed_gpu_names=['M6000'],
                      max_pending_jobs=1, max_running_jobs=1)]
        self.profile['layout_runtime'].update(backend='auto', pools=pools,
                                              dispatcher=dict(poll_interval_s=1, cpu_grace_s=0))
        NativeFixture.calls = 0; NativeFixture.write_final = True

    def prepared(self):
        result = prepare(self.study, self.profile, self.root/'prepared')
        shutil.copytree(result['input_directory'], result['campaign']['input_bundle']['path'])
        self.campaign = result['campaign']; self.policy = self.profile['deployment']
        self.catalog = Catalog(self.policy, module_root=Path(__file__).resolve().parents[1],
            run_command=lambda args: '0, GPU-a30, A30, 24576\n' if args[0] == 'nvidia-smi' else '')
        self.catalog.register(self.campaign)
        return result

    def candidate(self, pool, token, job_id):
        directory = self.catalog.directory(self.campaign['identity'])
        path = directory/'dispatch/submissions.json'
        ledger = read_json(path) if path.exists() else dict(candidates={})
        name = 'candidate-'+token[:8]
        ledger['candidates'][token] = dict(pool_id=pool, slurm_job_id=str(job_id), exact_job_name=name)
        atomic_json(path, ledger)
        host = 'cpu-node' if pool == 'cpu' else 'gpu-node'
        environment = dict(SLURM_JOB_ID=str(job_id), SLURM_JOB_NAME=name, SLURM_CPUS_PER_TASK='1',
                           CUDA_VISIBLE_DEVICES='GPU-a30')
        with patch.dict(os.environ, environment), patch('cameo_glue_bridge.remote.os.uname',
                return_value=os.uname_result(('Linux', host, 'fixture', 'fixture', 'x86_64'))), \
                patch('cameo_glue_bridge.layout_worker.run', side_effect=lambda req, policy: native_run(req, policy, runner_factory=NativeFixture)), \
                patch('cameo_glue_bridge.cuda_device.admit_visible_gpu', side_effect=self.admit_fixture):
            return self.catalog.candidate(self.campaign['identity'], pool, token)

    def admit_fixture(self, visibility, allowed_names, minimum_mb):
        return admit_gpu(visibility, self.catalog.run_command(['nvidia-smi']),
                         dict(self.policy, allowed_gpu_names=allowed_names), minimum_mb)

    def test_memory_compatibility_admits_a30_or_cpu_without_duplicating_rows(self):
        result = self.prepared()
        self.assertEqual(len(result['campaign']['jobs']), 2)
        for job in result['campaign']['jobs']:
            self.assertEqual(job['request']['eligible_pools'], ['cpu', 'a30'])
        layout = self.study.parent/self.definition['layouts'][0]['path']
        from cameo_glue_bridge.layout_sampling import sample_study
        row = sample_study(self.study)['rows'][0]
        cpu, _ = materialize(layout, row, backend='cpu')
        cuda, _ = materialize(layout, row, backend='cuda')
        self.assertEqual(cpu.find(".//simobj[@name='Compute']").get('type'), 'Fixture::Cpu')
        self.assertEqual(cuda.find(".//simobj[@name='Compute']").get('type'), 'Fixture::Cuda')
        self.assertEqual([e.text for e in cpu.findall('./libraries/library')], ['Fixture'])
        self.assertEqual([e.text for e in cuda.findall('./libraries/library')], ['Fixture', 'FixtureCuda'])
        self.assertEqual(cpu.find(".//simobj[@name='Air']/inputs/seed").text,
                         cuda.find(".//simobj[@name='Air']/inputs/seed").text)

    def test_one_allocation_one_case_and_mixed_archives_retrieve_authorized_variants(self):
        self.prepared()
        first = self.candidate('cpu', '1'*64, 101)
        second = self.candidate('a30', '2'*64, 102)
        self.assertEqual((first['status'], second['status']), ('verified-complete', 'verified-complete'))
        self.assertEqual((first['backend'], second['backend']), ('cpu', 'cuda'))
        self.assertNotEqual(first['index'], second['index'])
        self.assertEqual(NativeFixture.calls, 2)
        self.assertEqual(self.candidate('cpu', '1'*64, 101)['index'], first['index'])
        self.assertEqual(NativeFixture.calls, 2)
        self.assertEqual(self.candidate('a30', '3'*64, 103)['status'], 'no-work')
        self.assertEqual(NativeFixture.calls, 2)
        self.assertEqual(read_json(Path(first['archive'])/'provenance.json')['effective_cuda_visible_devices'], '')
        self.assertEqual(read_json(Path(second['archive'])/'provenance.json')['backend'], 'cuda')
        with self.assertRaisesRegex(ValueError, 'finish cancelling'):
            export_plan(self.catalog, self.campaign['identity'], 10**8)
        atomic_json(self.catalog.directory(self.campaign['identity'])/'dispatcher.json', dict(status='complete'))
        manifest, _ = export_plan(self.catalog, self.campaign['identity'], 10**8)
        self.assertEqual(manifest['case_count'], 2)
        actual = Path(first['archive'])/'request.json'
        request = read_json(actual); request['backend'] = 'cuda'; atomic_json(actual, request)
        with self.assertRaisesRegex(ValueError, 'authorized compute variant'):
            export_plan(self.catalog, self.campaign['identity'], 10**8)

    def test_cpu_minimum_is_rechecked_at_claim_without_blocking_gpu_or_existing_claim(self):
        self.profile['layout_runtime']['pools'][0]['minimum_unclaimed_jobs'] = 2
        self.prepared()
        first = self.candidate('cpu', '1'*64, 101)
        self.assertEqual(first['status'], 'verified-complete')
        blocked = self.candidate('cpu', '2'*64, 102)
        self.assertEqual(blocked['status'], 'no-work')
        self.assertEqual(blocked['reason'], 'below-cpu-minimum-unclaimed-jobs')
        self.assertEqual(blocked['eligible_unclaimed'], 1)
        self.assertEqual(blocked['native_invocations'], 0)
        directory = self.catalog.directory(self.campaign['identity'])
        self.assertFalse((directory/'dispatch/claims'/('2'*64+'.json')).exists())
        self.assertEqual(NativeFixture.calls, 1)
        self.assertEqual(self.candidate('cpu', '1'*64, 101)['index'], first['index'])
        self.assertEqual(self.candidate('a30', '3'*64, 103)['status'], 'verified-complete')
        self.assertEqual(NativeFixture.calls, 2)

    def test_cpu_minimum_policy_validation_and_zero_compatibility(self):
        pools = self.profile['layout_runtime']['pools']
        execution = dict(strategy='opportunistic-v1', pools=pools)
        self.assertIs(validate_execution(execution, self.profile['deployment']), execution)
        pools[0]['minimum_unclaimed_jobs'] = 0
        self.assertIs(validate_execution(execution, self.profile['deployment']), execution)
        for invalid in (-1, True, 1.5, '2'):
            pools[0]['minimum_unclaimed_jobs'] = invalid
            with self.assertRaisesRegex(ValueError, 'nonnegative integer'):
                validate_execution(execution, self.profile['deployment'])
        pools[0]['minimum_unclaimed_jobs'] = 0
        pools[1]['minimum_unclaimed_jobs'] = 0
        with self.assertRaisesRegex(ValueError, 'only to CPU pools'):
            validate_execution(execution, self.profile['deployment'])

    def test_gpu_rejection_is_durable_and_pauses_before_any_native_acquisition(self):
        self.prepared()
        self.catalog.run_command = lambda args: '0, GPU-a30, A30, 4000\n'
        result = self.candidate('a30', '4'*64, 104)
        directory = self.catalog.directory(self.campaign['identity'])
        self.assertEqual(result['status'], 'rejected-before-acquisition')
        self.assertTrue((directory/'pause.json').exists())
        self.assertTrue((directory/'dispatch/outcomes'/('4'*64+'.json')).exists())
        self.assertEqual(list((directory/'cases').glob('*.json')), [])
        self.assertEqual(NativeFixture.calls, 0)

    def test_gpu_final_configuration_cannot_silently_report_cpu_execution(self):
        self.prepared()
        class WrongFinal(NativeFixture):
            def run(self, configuration, directory, **kwargs):
                result = super().run(configuration, directory, **kwargs)
                path = Path(result.directory)/'Executor.xml'
                xml = parse_xml(path.read_bytes())
                xml.find(".//simobj[@name='Compute']").set('type', 'Fixture::Cpu')
                path.write_bytes(xml_bytes(xml))
                return result
        request = resolve_request(self.campaign['jobs'][0]['request'], self.campaign['execution']['pools'][1])
        with patch.dict(os.environ, {'CUDA_VISIBLE_DEVICES': 'GPU-a30'}):
            result = native_run(request, self.policy, runner_factory=WrongFinal)
        self.assertEqual(result['receipt']['execution_status'], 'worker-error')
        self.assertIn('compute variant differs', read_json(Path(result['archive'])/'outcome.json')['error'])
        self.assertTrue(any((self.root/'scratch').iterdir()))

    def test_compute_overrides_cannot_target_physical_values_or_seeds(self):
        path = self.study.parent/self.definition['layouts'][0]['path']
        original = read_json(path)
        for target in ('gain', 'medium-seed'):
            changed = deepcopy(original)
            changed['targets'][target]['execution_only'] = target == 'medium-seed'
            changed['execution_backends']['cuda']['overrides'] = {target: 1}
            atomic_json(path, changed)
            with self.assertRaisesRegex(ValueError, 'execution-only'):
                load_layout(path)
        atomic_json(path, original)
        execution = dict(strategy='opportunistic-v1', pools=self.profile['layout_runtime']['pools'])
        execution['pools'][0]['resources']['nodes'] = ['cpu-node', 'gpu-node']
        with self.assertRaisesRegex(ValueError, 'scheduler-node inventory'):
            validate_execution(execution, self.profile['deployment'])

    def test_candidate_resources_release_each_trial_and_dispatcher_detaches_ssh_fds(self):
        self.prepared()
        campaign_id = self.campaign['identity']
        cpu = self.catalog.candidate_command(campaign_id, 'cpu', 0, '5'*64)
        gpu = self.catalog.candidate_command(campaign_id, 'a30', 1, '6'*64)
        self.assertFalse(any(arg.startswith('--gres') for arg in cpu))
        self.assertIn('--gres=gpu:a30:1', gpu)
        self.assertIn('--no-requeue', gpu)
        self.assertIn('--nice=10000', gpu)
        self.assertIn('--nodes=1', gpu)
        self.assertNotIn('--array', ' '.join(gpu))
        script = Path(gpu[-1]).read_text()
        self.assertNotIn('while ', script)
        with patch('cameo_glue_bridge.remote.subprocess.Popen', return_value=SimpleNamespace(pid=999)) as popen:
            self.catalog.start_dispatcher(campaign_id)
        options = popen.call_args.kwargs
        self.assertTrue(options['start_new_session']); self.assertTrue(options['close_fds'])
        self.assertNotEqual(options['stdout'], None)

    def test_resume_metadata_refuses_unknown_or_reviewed_submissions(self):
        self.prepared()
        campaign_id = self.campaign['identity']; directory = self.catalog.directory(campaign_id)
        self.assertTrue(self.catalog.status(campaign_id)['execution']['dispatcher']['can_resume'])
        for state in ('requires-review', 'cancelled', 'complete'):
            atomic_json(directory/'dispatcher.json', dict(status=state))
            self.assertFalse(self.catalog.status(campaign_id)['execution']['dispatcher']['can_resume'])
        atomic_json(directory/'dispatcher.json', dict(status='stopped'))
        atomic_json(directory/'dispatch/submissions.json', dict(candidates={
            '9'*64: dict(pool_id='cpu', status='submission-pending')}))
        self.assertFalse(self.catalog.status(campaign_id)['execution']['dispatcher']['can_resume'])
        with patch('cameo_glue_bridge.remote.subprocess.Popen') as popen:
            with self.assertRaisesRegex(ValueError, 'explicit review'):
                self.catalog.start_dispatcher(campaign_id)
        popen.assert_not_called()


if __name__ == '__main__':
    unittest.main()
