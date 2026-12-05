"""Real process/file-lock contention between CPU and GPU candidate allocations."""
import multiprocessing
import os
from pathlib import Path
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from cameo_glue_bridge.contracts import atomic_json, read_json
import test_auto_execution as auto_fixture


@unittest.skipUnless('fork' in multiprocessing.get_all_start_methods(), 'Requires Linux file-lock process semantics')
class ClaimRaceTest(unittest.TestCase):
    def test_two_backends_contending_for_last_case_acquire_it_once(self):
        setup = auto_fixture.AutoExecutionTest(methodName='runTest')
        setup.setUp()
        self.addCleanup(setup.doCleanups)
        setup.definition['layouts'] = setup.definition['layouts'][:1]
        atomic_json(setup.study, setup.definition)
        setup.prepared()
        catalog, campaign = setup.catalog, setup.campaign
        campaign_id = campaign['identity']; directory = catalog.directory(campaign_id)
        tokens = ['a'*64, 'b'*64]
        atomic_json(directory/'dispatch/submissions.json', dict(candidates={
            tokens[0]: dict(pool_id='cpu', slurm_job_id='101', exact_job_name='race-cpu'),
            tokens[1]: dict(pool_id='a30', slurm_job_id='102', exact_job_name='race-gpu')}))
        context = multiprocessing.get_context('fork')
        start, results = context.Event(), context.Queue()
        invocations = directory/'mechanics-native-invocations.txt'

        def child(pool_id, token, job_id, host, job_name):
            def execute(campaign, directory, index, job, request, case_path, **kwargs):
                descriptor = os.open(invocations, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
                try:
                    os.write(descriptor, (str(index)+' '+request['backend']+'\n').encode())
                finally:
                    os.close(descriptor)
                time.sleep(.1)
                state = read_json(case_path)
                state.update(status='verified-complete', backend=request['backend'])
                atomic_json(case_path, state)
                return state
            environment = dict(SLURM_JOB_ID=job_id, SLURM_JOB_NAME=job_name,
                               SLURM_CPUS_PER_TASK='1', CUDA_VISIBLE_DEVICES='GPU-a30')
            with patch.dict(os.environ, environment), \
                    patch('cameo_glue_bridge.remote.os.uname', return_value=SimpleNamespace(nodename=host)), \
                    patch('cameo_glue_bridge.cuda_device.admit_visible_gpu', side_effect=setup.admit_fixture), \
                    patch.object(catalog, '_layout_case', side_effect=execute):
                if not start.wait(5):
                    raise TimeoutError('Race test did not start')
                result = catalog.candidate(campaign_id, pool_id, token)
                results.put(result['status'])

        workers = [context.Process(target=child, args=('cpu', tokens[0], '101', 'cpu-node', 'race-cpu')),
                   context.Process(target=child, args=('a30', tokens[1], '102', 'gpu-node', 'race-gpu'))]
        try:
            for worker in workers: worker.start()
            start.set()
            statuses = [results.get(timeout=10), results.get(timeout=10)]
            for worker in workers:
                worker.join(timeout=5)
                self.assertEqual(worker.exitcode, 0)
            self.assertCountEqual(statuses, ['verified-complete', 'no-work'])
            self.assertEqual(len(invocations.read_text().splitlines()), 1)
            self.assertEqual(len(list((directory/'dispatch/claims').glob('*.json'))), 1)
            self.assertEqual(read_json(directory/'cases/0.json')['status'], 'verified-complete')
            self.assertFalse((directory/'pause.json').exists())
        finally:
            for worker in workers:
                if worker.is_alive():
                    worker.terminate(); worker.join(timeout=5)
            results.close(); results.join_thread()


if __name__ == '__main__':
    unittest.main()
