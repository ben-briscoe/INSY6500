"""Production ceilings, core placement and cancellation without long simulations."""
from copy import deepcopy
import os
from pathlib import Path
import signal
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from cameo_glue_bridge.contracts import atomic_json, read_json, sealed
from cameo_glue_bridge.execution import (effective_caps, native_cpu_binding, resolve_request,
                                        validate_execution, verify_resolved_request)
from cameo_glue_bridge.layout_worker import run, verify_archive
import test_auto_execution as auto_fixture
from test_layout_pipeline import NativeFixture


class ExecutionLimitsTest(unittest.TestCase):
    setUp = auto_fixture.AutoExecutionTest.setUp
    prepared = auto_fixture.AutoExecutionTest.prepared

    def test_each_pool_can_select_only_an_approved_native_release(self):
        pools = deepcopy(self.profile['layout_runtime']['pools'])
        original = deepcopy(self.profile['layout_runtime']['release'])
        alternative = dict(original, path=str(self.root/'compatibility-release'), closure_identity='b'*64)
        pools[1]['release'] = deepcopy(alternative)
        execution = dict(strategy='opportunistic-v1', pools=pools)
        with self.assertRaisesRegex(ValueError, 'Pool native release'):
            validate_execution(execution, self.profile['deployment'])
        policy = deepcopy(self.profile['deployment'])
        policy['approved_releases'].append(deepcopy(alternative))
        validate_execution(execution, policy)
        template = dict(backend='auto',eligible_pools=['cpu','a30'],release=deepcopy(original),caps=dict(timeout_s=10))
        cpu = resolve_request(template,pools[0]); gpu = resolve_request(template,pools[1])
        self.assertEqual(cpu['release'],original)
        self.assertEqual(gpu['release'],alternative)
        self.assertEqual(template['release'],original)
        self.assertEqual(gpu['execution_selection']['base_request_identity'],
                         cpu['execution_selection']['base_request_identity'])
        verify_resolved_request(template,gpu,pools)
        gpu['release'] = deepcopy(original)
        with self.assertRaisesRegex(ValueError,'authorized compute variant'):
            verify_resolved_request(template,gpu,pools)
        gpu = resolve_request(template,pools[1]);gpu['release']['path']='changed'
        self.assertEqual(pools[1]['release'],alternative)

    def test_profile_records_both_default_and_pool_release_approvals(self):
        from cameo_glue_bridge.configure import layout_profile
        runtime = deepcopy(self.profile['layout_runtime'])
        alternate = dict(runtime['release'],path=str(self.root/'compatibility-release'),closure_identity='b'*64)
        runtime['pools'][1]['release'] = deepcopy(alternate)
        result = layout_profile(self.profile,runtime,
            remote_module_root=str(self.root/'compatibility-bridge'),
            remote_policy=str(self.root/'compatibility-bridge/deployment.json'),
            campaign_root=str(self.root/'compatibility-campaigns'),
            request_root=str(self.root/'compatibility-requests'),output=self.root/'compatibility-profile.json')
        self.assertEqual(result['deployment']['approved_releases'],[runtime['release'],alternate])
        self.assertEqual(result['layout_runtime']['release'],self.profile['layout_runtime']['release'])

    def long_profile(self):
        policy = deepcopy(self.profile['deployment']); policy.pop('identity')
        policy['max_time_s'] = 48*3600+600
        self.profile['deployment'] = sealed(policy)
        pools = self.profile['layout_runtime']['pools']
        for pool, limit in zip(pools[:2], (48*3600, 2*3600)):
            pool['resources'].update(cpus_per_task=2, time_limit_s=limit+600)
            pool.update(caps=dict(timeout_s=limit), stage_out_s=600,
                        native_affinity=dict(strategy='physical-core', threads=1, offset=0))
        return pools

    @unittest.skipUnless(hasattr(os, 'sched_getaffinity'), 'Linux CPU affinity required')
    def test_cpu_and_gpu_have_independent_genuine_native_ceilings(self):
        pools = self.long_profile(); self.prepared()
        original = self.campaign['jobs'][0]['request']
        self.assertEqual(original['caps']['timeout_s'], 10)
        captured = []

        class CapturingRunner(NativeFixture):
            def __init__(self, *args, **kwargs):
                captured.append(dict(timeout=kwargs['timeout_s'], provenance=kwargs['provenance']))

            def run(self, *args, **kwargs):
                captured[-1]['native_affinity'] = sorted(os.sched_getaffinity(0))
                captured[-1]['native_threads'] = os.environ['OMP_NUM_THREADS']
                return super().run(*args, **kwargs)

        original_affinity = os.sched_getaffinity(0)
        for pool, job in zip(pools[:2], self.campaign['jobs']):
            request = resolve_request(job['request'], pool, hardware=dict(pool_slot=0))
            self.assertEqual(request['caps']['timeout_s'], pool['caps']['timeout_s'])
            with patch.dict(os.environ, {'CUDA_VISIBLE_DEVICES': 'GPU-fixture'}):
                result = run(request, self.policy, runner_factory=CapturingRunner)
            self.assertEqual(result['receipt']['execution_status'], 'complete')
            self.assertEqual(os.sched_getaffinity(0), original_affinity)
            self.assertEqual(len(captured[-1]['native_affinity']), 1)
            self.assertEqual(captured[-1]['native_threads'], '1')
            self.assertEqual(captured[-1]['provenance']['native_cpu_binding']['selected_cpus'], captured[-1]['native_affinity'])
            verify_resolved_request(job['request'], read_json(Path(result['archive'])/'request.json'), pools)
        self.assertEqual([row['timeout'] for row in captured], [48*3600, 2*3600])

    def test_pool_caps_preserve_stageout_and_reject_unknown_overrides(self):
        pools = self.long_profile()
        execution = dict(strategy='opportunistic-v1', pools=pools)
        validate_execution(execution, self.profile['deployment'])
        for bad in (48*3600+1, float('inf'), float('nan'), True):
            changed = deepcopy(pools); changed[0]['caps']['timeout_s'] = bad
            with self.assertRaises(ValueError):
                validate_execution(dict(strategy='opportunistic-v1', pools=changed), self.profile['deployment'])
        changed = deepcopy(pools); changed[0]['caps']['seed'] = 123
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            validate_execution(dict(strategy='opportunistic-v1', pools=changed), self.profile['deployment'])
        changed = deepcopy(pools); changed[0]['stage_out_s'] = '600'
        with self.assertRaises(ValueError):
            validate_execution(dict(strategy='opportunistic-v1', pools=changed), self.profile['deployment'])

    def test_batch_requests_long_wall_limits_but_one_native_thread(self):
        self.long_profile(); self.prepared()
        for pool, minutes in [('cpu', 2890), ('a30', 130)]:
            argv = self.catalog.candidate_command(self.campaign['identity'], pool, 0, ('a' if pool=='cpu' else 'b')*64)
            self.assertIn('--time='+str(minutes), argv)
            text = Path(argv[-1]).read_text()
            self.assertIn('OMP_NUM_THREADS=1', text)
            self.assertIn('OPENBLAS_NUM_THREADS=1', text)
            self.assertNotIn('srun', text)

    def test_verified_interruption_archives_partial_output_and_cleans_scratch(self):
        self.prepared()
        request = resolve_request(self.campaign['jobs'][0]['request'], self.campaign['execution']['pools'][0])

        class InterruptedRunner(NativeFixture):
            def run(self, configuration, directory, **kwargs):
                Path(directory).mkdir()
                (Path(directory)/'partial.txt').write_text('owned partial result')
                signal.raise_signal(signal.SIGTERM)

        result = run(request, self.policy, runner_factory=InterruptedRunner)
        self.assertEqual(result['receipt']['execution_status'], 'interrupted')
        self.assertEqual(verify_archive(result['archive'], result['receipt']['request_identity'])['execution_status'], 'interrupted')
        self.assertEqual((Path(result['archive'])/'output/partial.txt').read_text(), 'owned partial result')
        self.assertFalse(any((self.root/'scratch').iterdir()))

    def test_requested_campaign_cancellation_is_recorded_as_cancelled(self):
        self.prepared()
        directory = self.catalog.directory(self.campaign['identity'])
        job = self.campaign['jobs'][0]
        request = resolve_request(job['request'], self.campaign['execution']['pools'][0])

        class CancelledRunner(NativeFixture):
            def run(self, configuration, output, **kwargs):
                Path(output).mkdir()
                (Path(output)/'partial.txt').write_text('stopped by user')
                atomic_json(directory/'cancel-request.json', dict(reason='user cancellation'))
                signal.raise_signal(signal.SIGTERM)

        with patch.dict(os.environ, {'SLURM_JOB_ID': '301'}), \
                patch('cameo_glue_bridge.layout_worker.run', side_effect=lambda req, policy: run(req, policy, runner_factory=CancelledRunner)):
            result = self.catalog._layout_case(self.campaign, directory, 0, job, request,
                directory/'cases/0.json', resources=self.campaign['execution']['pools'][0]['resources'])
        self.assertEqual(result['status'], 'cancelled')
        self.assertEqual(result['native_execution_status'], 'interrupted')
        self.assertFalse((directory/'pause.json').exists())
        self.assertFalse(any((self.root/'scratch').iterdir()))

    @unittest.skipUnless(os.name == 'posix', 'POSIX native process group required')
    def test_real_native_process_group_stops_before_partial_archive_cleanup(self):
        from cameo_glue_bridge.native_runner import _execute
        self.prepared()
        request = resolve_request(self.campaign['jobs'][0]['request'], self.campaign['execution']['pools'][0])
        senders = []

        class ProcessRunner:
            def __init__(self, *args, **kwargs):
                self.timeout = kwargs['timeout_s']

            def run(self, configuration, directory, **kwargs):
                output = Path(directory); output.mkdir()
                marker = output/'native-pid.txt'

                def cancel_when_started():
                    deadline = time.monotonic()+2
                    while not marker.exists() and time.monotonic() < deadline:
                        time.sleep(.005)
                    if marker.exists():
                        os.kill(os.getpid(), signal.SIGTERM)

                sender = threading.Thread(target=cancel_when_started, daemon=True)
                senders.append(sender); sender.start()
                source = "import os,pathlib,time;pathlib.Path(__import__('sys').argv[1]).write_text(str(os.getpid()));time.sleep(60)"
                with (output/'native.log').open('wb') as log:
                    _execute([sys.executable, '-c', source, str(marker)], log, self.timeout)
                raise AssertionError('Cancellation must interrupt the real child')

        result = run(request, self.policy, runner_factory=ProcessRunner)
        for sender in senders: sender.join(timeout=2)
        self.assertEqual(result['receipt']['execution_status'], 'interrupted')
        native_pid = int((Path(result['archive'])/'output/native-pid.txt').read_text())
        self.assertFalse((Path('/proc')/str(native_pid)).exists())
        self.assertFalse(any((self.root/'scratch').iterdir()))


class CoreBindingTest(unittest.TestCase):
    def test_core_selection_groups_siblings_and_never_leaves_allocation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for cpu, core in [(2, 0), (3, 0), (4, 1), (5, 1)]:
                path = root/('cpu'+str(cpu))/'topology'; path.mkdir(parents=True)
                (path/'physical_package_id').write_text('0')
                (path/'core_id').write_text(str(core))
            spec = dict(strategy='physical-core', threads=1, offset=0)
            first = native_cpu_binding(spec, 0, allowed={2, 3, 4, 5}, topology=root)
            second = native_cpu_binding(spec, 1, allowed={2, 3, 4, 5}, topology=root)
            self.assertEqual(first['selected_cpus'], [2]); self.assertEqual(second['selected_cpus'], [4])
            subset = native_cpu_binding(dict(spec, offset=1), 0, allowed={3, 5}, topology=root)
            self.assertEqual(subset['selected_cpus'], [5])
            with self.assertRaises(ValueError):
                native_cpu_binding(dict(spec, threads=3), 0, allowed={2, 3, 4, 5}, topology=root)
            with self.assertRaises(FileNotFoundError):
                native_cpu_binding(spec, 0, allowed={999}, topology=root)


if __name__ == '__main__':
    unittest.main()
