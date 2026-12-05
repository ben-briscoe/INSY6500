"""Scheduling behavior, unknown submissions and cancellation races; no physics mocks."""
import fcntl
import hashlib
from pathlib import Path
import tempfile
import unittest

from cameo_glue_bridge.contracts import atomic_json, read_json
from cameo_glue_bridge.dispatcher import Dispatcher, SubmissionUncertain


class Scheduler:
    def __init__(self, root, count=8):
        self.root = Path(root)
        (self.root/'cases').mkdir()
        self.campaign_id = 'a'*64
        self.policy = dict(gpu_scheduler_verified=True)
        self.campaign = dict(jobs=[dict(logical_id=hashlib.sha256(str(i).encode()).hexdigest(),
                                              request=dict(eligible_pools=['cpu', 'gpu'])) for i in range(count)],
            execution=dict(strategy='opportunistic-v1', dispatcher=dict(poll_interval_s=1, cpu_grace_s=0),
                pools=[dict(id='cpu', backend='cpu', max_pending_jobs=2, max_running_jobs=3),
                       dict(id='gpu', backend='cuda', max_pending_jobs=2, max_running_jobs=2)]))
        self.live = {}
        self.calls = []
        self.next_job = 100
        self.lose_next_reply = False

    def load(self, campaign_id):
        assert campaign_id == self.campaign_id
        return self.campaign

    def directory(self, campaign_id):
        assert campaign_id == self.campaign_id
        return self.root

    def candidate_command(self, campaign_id, pool_id, sequence, token):
        path = self.root/('candidate-'+str(sequence)+'.sh')
        path.write_text('#!/bin/sh\nexit 0\n')
        return ['sbatch', '--parsable', '--job-name=cg-'+campaign_id[:24]+'-'+pool_id+'-'+str(sequence),
                '--comment=cg:'+campaign_id+':'+token, str(path)]

    def run_command(self, argv):
        self.calls.append(argv)
        if argv[0] == 'squeue':
            return '\n'.join('|'.join([job_id, row['state'], row['name'], row['comment'], 'test-user'])
                             for job_id, row in self.live.items())
        if argv[0] == 'sbatch':
            # The durable intent must already exist before sbatch is invoked.
            state = read_json(self.root/'dispatch/submissions.json')
            pending = [row for row in state['candidates'].values() if row['status']=='submission-pending']
            assert len(pending) == 1
            record = pending[0]
            job_id = str(self.next_job); self.next_job += 1
            self.live[job_id] = dict(state='PENDING', name=record['exact_job_name'], comment=record['comment'])
            if self.lose_next_reply:
                self.lose_next_reply = False
                raise TimeoutError('Reply lost after scheduler accepted the job')
            return job_id+'\n'
        if argv[0] == 'scancel':
            assert argv[1] == '--state=PENDING'
            for job_id in argv[2:]:
                row = self.live[job_id]
                token = row['comment'].rsplit(':', 1)[1]
                assert (self.root/'dispatch/cancelled'/(token+'.json')).is_file()
                # Test cancellation does not request a known running job.
                assert row['state'] == 'PENDING'
                self.live.pop(job_id)
            return ''
        raise AssertionError(argv)

    def claim(self, index, token=None, job_id=None, status='verified-complete'):
        value = dict(index=index, logical_id=self.campaign['jobs'][index]['logical_id'], status=status)
        if token is not None:
            value.update(candidate_token=token, slurm_job_id=str(job_id))
        atomic_json(self.root/'cases'/(str(index)+'.json'), value)


class DispatcherTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.scheduler = Scheduler(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def dispatcher(self, **kwargs):
        return Dispatcher(self.scheduler, self.scheduler.campaign_id, **kwargs)

    def test_gpu_first_bounded_windows_and_running_cap(self):
        dispatcher = self.dispatcher()
        dispatcher.tick()
        submitted = [call for call in self.scheduler.calls if call[0]=='sbatch']
        self.assertEqual(len(submitted), 4)
        self.assertIn('-gpu-', submitted[0][2])
        self.assertIn('-gpu-', submitted[1][2])
        dispatcher.tick()
        self.assertEqual(sum(call[0]=='sbatch' for call in self.scheduler.calls), 4)
        for job in self.scheduler.live.values(): job['state'] = 'RUNNING'
        dispatcher.tick()
        self.assertEqual(sum(call[0]=='sbatch' for call in self.scheduler.calls), 5)
        dispatcher.tick()
        self.assertEqual(sum(call[0]=='sbatch' for call in self.scheduler.calls), 5)

    def test_direct_dispatch_requires_verified_gpu_deployment(self):
        self.scheduler.policy['gpu_scheduler_verified'] = False
        with self.assertRaisesRegex(ValueError, 'verified GPU deployment'):
            self.dispatcher()

    def test_pool_slots_remain_unique_and_reuse_only_finished_allocations(self):
        dispatcher = self.dispatcher(); dispatcher.tick()
        for value in self.scheduler.live.values(): value['state'] = 'RUNNING'
        dispatcher.tick()
        path = self.scheduler.root/'dispatch/submissions.json'
        before = read_json(path)['candidates']
        cpu = {token: record for token, record in before.items() if record['pool_id'] == 'cpu'}
        self.assertEqual({r['pool_slot'] for r in cpu.values()}, {0, 1, 2})
        token, released = next((token, row) for token, row in cpu.items() if row['pool_slot'] == 0)
        self.scheduler.live.pop(released['slurm_job_id'])
        self.scheduler.claim(0, token, released['slurm_job_id'])
        dispatcher.tick()
        after = read_json(path)['candidates']
        self.assertEqual(after[token]['status'], 'finished')
        active = [r for r in after.values() if r['pool_id'] == 'cpu' and r['status'] != 'finished']
        self.assertEqual(len(active), 3)
        self.assertEqual({r['pool_slot'] for r in active}, {0, 1, 2})

    def test_lost_reply_reconciles_exact_comment_without_second_submission(self):
        self.scheduler.lose_next_reply = True
        first = self.dispatcher().run(max_iterations=1)
        self.assertEqual(first['status'], 'requires-review')
        pending = read_json(self.scheduler.root/'dispatch/submissions.json')
        self.assertEqual(len(pending['candidates']), 1)
        token = next(iter(pending['candidates']))
        self.assertEqual(pending['candidates'][token]['status'], 'submission-pending')
        self.dispatcher().run(max_iterations=1)
        records = read_json(self.scheduler.root/'dispatch/submissions.json')['candidates']
        self.assertEqual(records[token]['slurm_job_id'], '100')
        self.assertEqual(sum(call[0]=='sbatch' for call in self.scheduler.calls), 4)

    def test_unknown_submission_without_live_identity_is_not_repeated(self):
        self.scheduler.lose_next_reply = True
        self.dispatcher().run(max_iterations=1)
        self.scheduler.live.clear()
        state = self.dispatcher().run(max_iterations=1)
        self.assertEqual(state['status'], 'requires-review')
        self.assertIn('SubmissionUncertain', state['error'])
        self.assertEqual(sum(call[0]=='sbatch' for call in self.scheduler.calls), 1)

    def test_unknown_submission_can_reconcile_a_completed_claim(self):
        self.scheduler.lose_next_reply = True
        self.dispatcher().run(max_iterations=1)
        data = read_json(self.scheduler.root/'dispatch/submissions.json')
        token = next(iter(data['candidates']))
        self.scheduler.live.clear()
        self.scheduler.claim(0, token, 100)
        dispatcher = self.dispatcher()
        dispatcher.tick()
        record = read_json(self.scheduler.root/'dispatch/submissions.json')['candidates'][token]
        self.assertEqual(record['slurm_job_id'], '100')
        self.assertEqual(record['status'], 'finished')

    def test_no_eligible_work_cancels_only_own_pending_candidates(self):
        dispatcher = self.dispatcher()
        dispatcher.tick()
        self.scheduler.live['100']['state'] = 'RUNNING'
        self.scheduler.live['999'] = dict(state='PENDING', name='someone-else', comment='unrelated')
        for index in range(len(self.scheduler.campaign['jobs'])): self.scheduler.claim(index)
        state = dispatcher.tick()
        self.assertEqual(state['status'], 'complete')
        self.assertEqual(set(self.scheduler.live), {'100', '999'})
        cancelled = next(call for call in self.scheduler.calls if call[0]=='scancel')
        self.assertEqual(set(cancelled[2:]), {'101', '102', '103'})

    def test_state_filter_race_still_writes_stop_marker_under_claim_lock(self):
        dispatcher = self.dispatcher()
        dispatcher.tick()
        for index in range(len(self.scheduler.campaign['jobs'])): self.scheduler.claim(index)
        original = self.scheduler.run_command
        def racing(argv):
            if argv[0]=='scancel':
                # scancel's client-side state filter may see this late start.
                job_id = argv[2]
                token = self.scheduler.live[job_id]['comment'].rsplit(':',1)[1]
                self.assertTrue((self.scheduler.root/'dispatch/cancelled'/(token+'.json')).exists())
                with (self.scheduler.root/'.claim.lock').open('a+b') as contender:
                    with self.assertRaises(BlockingIOError):
                        fcntl.flock(contender.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return original(argv)
        self.scheduler.run_command = racing
        self.assertEqual(dispatcher.tick()['status'], 'complete')

    def test_cpu_grace_keeps_gpu_opportunities_first(self):
        clock = [10.]
        self.scheduler.campaign['execution']['dispatcher']['cpu_grace_s'] = 5
        dispatcher = self.dispatcher(clock=lambda: clock[0])
        dispatcher._publish('running', {})
        dispatcher.tick()
        self.assertEqual(len(self.scheduler.live), 2)
        clock[0] += 6
        dispatcher.tick()
        self.assertEqual(len(self.scheduler.live), 4)

    def test_pool_eligibility_prevents_small_gpu_claim_candidates(self):
        for job in self.scheduler.campaign['jobs']: job['request']['eligible_pools'] = ['cpu']
        self.dispatcher().tick()
        commands = [call for call in self.scheduler.calls if call[0]=='sbatch']
        self.assertEqual(len(commands), 2)
        self.assertTrue(all('-cpu-' in call[2] for call in commands))

    def test_cpu_minimum_counts_only_pool_eligible_unclaimed_work(self):
        self.scheduler.campaign['execution']['pools'][0]['minimum_unclaimed_jobs'] = 2
        for job in self.scheduler.campaign['jobs'][1:]:
            job['request']['eligible_pools'] = ['gpu']
        state = self.dispatcher().tick()
        commands = [call for call in self.scheduler.calls if call[0]=='sbatch']
        self.assertEqual(len(commands), 2)
        self.assertTrue(all('-gpu-' in call[2] for call in commands))
        cpu = next(pool for pool in state['pools'] if pool['backend']=='cpu')
        self.assertEqual(cpu['eligible_unclaimed'], 1)
        self.assertTrue(cpu['below_cpu_minimum'])

    def test_cpu_minimum_cancels_pending_only_and_keeps_running_cpu_and_gpu(self):
        self.scheduler.campaign['execution']['pools'][0]['minimum_unclaimed_jobs'] = 8
        dispatcher = self.dispatcher(); dispatcher.tick()  # Equality still admits CPU work.
        records = read_json(self.scheduler.root/'dispatch/submissions.json')['candidates']
        token = next(token for token, record in records.items() if record['slurm_job_id']=='102')
        self.scheduler.live['102']['state'] = 'RUNNING'
        self.scheduler.claim(0, token, 102, status='running')
        state = dispatcher.tick()
        self.assertEqual(set(self.scheduler.live), {'100', '101', '102'})
        self.assertEqual(sum(call[0]=='sbatch' for call in self.scheduler.calls), 4)
        self.assertEqual(next(call for call in self.scheduler.calls if call[0]=='scancel')[2:], ['103'])
        self.assertEqual(read_json(self.scheduler.root/'cases/0.json')['status'], 'running')
        cpu = next(pool for pool in state['pools'] if pool['backend']=='cpu')
        self.assertEqual((cpu['running'], cpu['submitted_this_pass']), (1, 0))

    def test_pending_claim_is_not_cancelled(self):
        dispatcher = self.dispatcher(); dispatcher.tick()
        records = read_json(self.scheduler.root/'dispatch/submissions.json')['candidates']
        token = next(token for token, record in records.items() if record['slurm_job_id']=='102')
        atomic_json(self.scheduler.root/'dispatch/claims'/(token+'.json'), dict(index=0))
        dispatcher._cancel_pending(list(records.values()), dispatcher._snapshot())
        self.assertEqual(set(self.scheduler.live), {'102'})

    def test_second_dispatcher_does_not_submit_under_active_lock(self):
        with (self.scheduler.root/'.dispatcher.lock').open('a+b') as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            state = self.dispatcher().run(max_iterations=1)
        self.assertEqual(state['status'], 'already-running')
        self.assertFalse(self.scheduler.calls)

    def test_completed_claim_disappearance_requires_review(self):
        self.scheduler.claim(0)
        dispatcher = self.dispatcher()
        dispatcher._cases()
        (self.scheduler.root/'cases/0.json').unlink()
        with self.assertRaisesRegex(ValueError, 'claim disappeared'):
            dispatcher._cases()

    def test_complete_dispatcher_resume_preserves_final_retrieval_snapshot(self):
        for index in range(len(self.scheduler.campaign['jobs'])): self.scheduler.claim(index)
        first = self.dispatcher().run(max_iterations=1)
        self.assertEqual(first['status'], 'complete')
        path = self.scheduler.root/'dispatcher.json'
        before = path.read_bytes()
        self.scheduler.calls.clear()
        second = self.dispatcher().run(max_iterations=1)
        self.assertEqual(second, first)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.scheduler.calls, [])

    def test_pause_stops_new_candidates_and_leaves_running_jobs(self):
        dispatcher = self.dispatcher()
        dispatcher.tick()
        self.scheduler.live['100']['state'] = 'RUNNING'
        atomic_json(self.scheduler.root/'pause.json', dict(reason='Review failed run'))
        state = dispatcher.tick()
        self.assertEqual(state['status'], 'paused')
        self.assertEqual(set(self.scheduler.live), {'100'})
        self.assertEqual(sum(call[0]=='sbatch' for call in self.scheduler.calls), 4)

    def test_lost_claimed_allocation_requires_review_without_reacquisition(self):
        clock = [10.]
        dispatcher = self.dispatcher(clock=lambda: clock[0])
        dispatcher.tick()
        records = read_json(self.scheduler.root/'dispatch/submissions.json')['candidates']
        token = next(token for token, record in records.items() if record['slurm_job_id']=='100')
        self.scheduler.claim(0, token, 100, status='running')
        self.scheduler.live.pop('100')
        dispatcher.tick()
        clock[0] += 2
        before = sum(call[0]=='sbatch' for call in self.scheduler.calls)
        with self.assertRaisesRegex(SubmissionUncertain, 'allocation disappeared'):
            dispatcher.tick()
        self.assertEqual(sum(call[0]=='sbatch' for call in self.scheduler.calls), before)


if __name__ == '__main__':
    unittest.main()
