"""GPU availability gates preserve priority and never depend on CPU jobs."""
import fcntl
import hashlib
import os
from pathlib import Path
import tempfile
import unittest

from cameo_glue_bridge.contracts import atomic_json, read_json, sealed
from cameo_glue_bridge.queue_guard import QueueGuard


class QueueGuardTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.directory = self.root/'campaign'
        self.directory.mkdir(mode=0o700)
        campaign = sealed(dict(schema='cameo-glue-layout-campaign-v1', execution=dict(
            pools=[dict(id='cpu', backend='cpu', max_running_jobs=24,
                        resources=dict(nice=10000, nodes=['hel-node1'], cpus_per_task=2,
                                       memory_mb=16384, gpus_per_task=0)),
                   dict(id='gpu', backend='cuda',
                        resources=dict(nice=10000, nodes=['hel-node1'], gpus_per_task=1,
                                       gpu_type='a30'))])))
        self.campaign_id = campaign['identity']
        atomic_json(self.directory/'campaign.json', campaign)
        atomic_json(self.directory/'dispatcher.json',
                    dict(campaign_id=self.campaign_id, status='running'))
        self.state_directory = self.root/'queue-state'
        self.state_directory.mkdir(mode=0o700)
        self.config = dict(schema='glue-gpu-queue-gate-v1',
            campaigns=[dict(campaign_id=self.campaign_id, directory=str(self.directory))],
            state_directory=str(self.state_directory),
            gpu_capacity_by_node={'hel-node1': 2}, poll_interval_s=30)
        self.records = {}
        self.rows = {}
        self.calls = []
        self.failure = None
        self.raw_snapshot = None
        self._save_records()

    def tearDown(self):
        self.temporary.cleanup()

    def _save_records(self):
        atomic_json(self.directory/'dispatch/submissions.json', dict(
            schema='glue-opportunistic-submissions-v1', campaign_id=self.campaign_id,
            candidates=self.records))

    def add_job(self, job_id, *, backend='cuda', state='PENDING', dependency='(null)'):
        job_id = str(job_id)
        token = hashlib.sha256(job_id.encode()).hexdigest()
        pool = 'gpu' if backend == 'cuda' else 'cpu'
        name = 'cg-test-'+pool+'-'+job_id
        comment = 'cg:'+self.campaign_id+':'+token
        self.records[token] = dict(token=token, slurm_job_id=job_id, pool_id=pool,
            exact_job_name=name, comment=comment, status='submitted')
        self.rows[job_id] = [job_id, state, name, comment, str(os.getuid()),
                            'hel-node1' if state == 'RUNNING' else '',
                            'gres:gpu:a30:1' if backend == 'cuda' else '(null)', dependency]
        self._save_records()
        return token

    def add_anchors(self):
        self.add_job(101, state='RUNNING')
        self.add_job(102, state='RUNNING')

    def command(self, argv):
        self.calls.append(argv)
        if self.failure == argv[0]:
            raise RuntimeError('Simulated '+argv[0]+' failure')
        if argv[0] == 'squeue':
            self.assertEqual(argv, ['squeue', '--noheader', '--user='+str(os.getuid()),
                '--format=%i|%T|%j|%k|%U|%N|%b|%E'])
            if self.raw_snapshot is not None:
                return self.raw_snapshot
            return '\n'.join('|'.join(row) for row in self.rows.values())
        self.assertEqual(argv[:2], ['scontrol', 'update'])
        self.assertEqual(argv[3], 'Dependency=afterany:101?afterany:102')
        self.assertFalse(any('Nice=' in arg or 'Priority=' in arg for arg in argv))
        self.assertNotIn(',', argv[3])
        self.assertTrue(argv[2].startswith('JobId='))
        ids = argv[2].split('=', 1)[1].split(',')
        self.assertEqual(ids, sorted(ids, key=int))
        for job_id in ids:
            self.assertEqual(self.rows[job_id][1], 'PENDING')
            self.assertIn('-gpu-', self.rows[job_id][2])
            self.assertIn(self.rows[job_id][7], ('', '(null)'))
            self.rows[job_id][7] = 'afterany:101?afterany:102'
        return ''

    def guard(self):
        return QueueGuard(self.config, run_command=self.command, uid=os.getuid())

    def updates(self):
        return [call for call in self.calls if call[0] == 'scontrol']

    def test_gates_only_unconstrained_pending_gpu_using_either_running_gpu(self):
        self.add_anchors()
        self.add_job(31)
        self.add_job(7, dependency='')
        self.add_job(19, dependency='afterok:222')
        self.add_job(20, dependency='afterany:101?afterany:102')
        guard = self.guard()
        result = guard.tick()
        self.assertEqual(result['status'], 'running')
        self.assertEqual(result['gated_job_ids'], ['7', '31'])
        self.assertEqual(result['gates_by_node'], {'hel-node1': 'afterany:101?afterany:102'})
        self.assertEqual(self.updates(), [['scontrol', 'update', 'JobId=7,31',
                                         'Dependency=afterany:101?afterany:102']])
        self.assertEqual(guard.tick()['gated_job_ids'], [])
        self.assertEqual(len(self.updates()), 1)
        self.assertEqual(self.rows['19'][7], 'afterok:222')

    def test_existing_guard_gates_replacement_candidate_on_later_tick(self):
        self.add_anchors()
        self.add_job(31)
        guard = self.guard()
        self.assertEqual(guard.tick()['gated_job_ids'], ['31'])
        self.add_job(44)
        self.assertEqual(guard.tick()['gated_job_ids'], ['44'])
        self.assertEqual(self.rows['31'][7], 'afterany:101?afterany:102')
        self.assertEqual(self.updates(), [
            ['scontrol', 'update', 'JobId=31', 'Dependency=afterany:101?afterany:102'],
            ['scontrol', 'update', 'JobId=44', 'Dependency=afterany:101?afterany:102']])

    def test_dry_run_reports_eligibility_without_changing_later_action(self):
        self.add_anchors()
        self.add_job(31)
        guard = self.guard()
        result = guard.tick(dry_run=True)
        self.assertEqual(result['eligible_job_ids'], ['31'])
        self.assertEqual(result['gated_job_ids'], [])
        self.assertEqual(self.rows['31'][7], '(null)')
        self.assertEqual(self.updates(), [])
        self.assertEqual(guard.tick()['gated_job_ids'], ['31'])
        self.assertEqual(len(self.updates()), 1)

    def test_excludes_other_users_states_pools_and_mismatched_identity(self):
        self.add_anchors()
        self.add_job(10, backend='cpu')
        self.add_job(11, state='COMPLETING')
        self.add_job(12)
        self.rows['12'][4] = str(os.getuid()+1)
        self.add_job(13)
        self.rows['13'][3] = 'cg:'+'f'*64+':'+'a'*64
        self.add_job(14)
        self.rows['14'][3] = 'cg:'+self.campaign_id+':'+'b'*64
        self.add_job(15)
        self.rows['15'][2] += '-different'
        token = self.add_job(16)
        self.records[token]['slurm_job_id'] = '116'
        self._save_records()
        self.assertEqual(self.guard().tick()['gated_job_ids'], [])
        self.assertEqual(self.updates(), [])

    def test_no_gate_unless_both_known_a30s_are_running_on_the_expected_node(self):
        self.add_anchors()
        self.add_job(31)
        original = list(self.rows['102'])
        for field, value in ((1, 'COMPLETING'), (4, str(os.getuid()+1)),
                             (5, 'hel-hd1'), (6, 'gres:gpu:m6000:1'), (6, 'gres:gpu:a30:2')):
            with self.subTest(field=field, value=value):
                self.rows['102'] = list(original)
                self.rows['102'][field] = value
                result = self.guard().tick()
                self.assertEqual(result['gated_job_ids'], [])
                self.assertEqual(self.updates(), [])
        self.rows.pop('102')
        self.assertEqual(self.guard().tick()['gated_job_ids'], [])
        self.assertEqual(self.updates(), [])

    def test_inactive_campaigns_exit_without_scheduler_query(self):
        for status in ('complete', 'cancelled', 'paused', 'requires-review'):
            with self.subTest(status=status):
                atomic_json(self.directory/'dispatcher.json',
                    dict(campaign_id=self.campaign_id, status=status))
                self.assertEqual(self.guard().tick()['status'], 'complete')
                self.assertEqual(self.calls, [])

    def test_pause_and_cancel_markers_prevent_changes(self):
        for name in ('pause.json', 'cancel-request.json'):
            with self.subTest(marker=name):
                path = self.directory/name
                atomic_json(path, dict(reason='User requested pause'))
                self.assertEqual(self.guard().tick()['status'], 'complete')
                self.assertEqual(self.calls, [])
                path.unlink()

    def test_malformed_and_failed_snapshot_cannot_gate_jobs(self):
        self.add_anchors()
        self.add_job(31)
        for snapshot in ('broken|row', '10|PENDING|name|comment|not-a-uid||gpu:a30:1|(null)'):
            with self.subTest(snapshot=snapshot):
                self.raw_snapshot = snapshot
                with self.assertRaises(ValueError):
                    self.guard().tick()
                self.assertEqual(self.updates(), [])
        self.raw_snapshot = None
        self.failure = 'squeue'
        with self.assertRaises(RuntimeError):
            self.guard().tick()
        self.assertEqual(self.updates(), [])

    def test_failed_update_is_reported_as_failure(self):
        self.add_anchors()
        self.add_job(31)
        self.failure = 'scontrol'
        with self.assertRaises(RuntimeError):
            self.guard().tick()
        self.assertEqual(self.rows['31'][7], '(null)')

    def test_invalid_seal_is_rejected_before_scheduler_access(self):
        campaign = read_json(self.directory/'campaign.json')
        campaign['execution']['pools'][1]['backend'] = 'cpu'
        atomic_json(self.directory/'campaign.json', campaign)
        with self.assertRaises(ValueError):
            self.guard()
        self.assertEqual(self.calls, [])

    def test_second_instance_cannot_act_while_lock_is_held(self):
        with (self.state_directory/'run.lock').open('w') as lock:
            os.chmod(lock.name, 0o600)
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self.guard().run(max_iterations=1)['status'], 'already-running')
        self.assertEqual(self.calls, [])


if __name__ == '__main__':
    unittest.main()
