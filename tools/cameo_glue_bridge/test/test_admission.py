"""Cross-campaign admission uses pinned evidence and survives claim-time races."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from cameo_glue_bridge.admission import AdmissionGates, validate_gates
from cameo_glue_bridge.contracts import atomic_json, read_json, sealed, sha
from cameo_glue_bridge.dispatcher import Dispatcher
from test_dispatcher import Scheduler
import test_auto_execution


class Source:
    def __init__(self, root, count=2):
        self.policy = sealed(dict(schema='cameo-glue-deployment-v1'))
        self.campaign = sealed(dict(schema='cameo-glue-layout-campaign-v1',
            deployment_id=self.policy['identity'], jobs=[dict(logical_id=str(i)*64) for i in range(count)]))
        self.directory = Path(root)/self.campaign['identity']
        (self.directory/'cases').mkdir(parents=True)
        atomic_json(self.directory/'campaign.json', self.campaign)
        atomic_json(self.directory/'deployment.json', self.policy)
        self.state('running')
        self.spec = dict(directory=str(self.directory), campaign_id=self.campaign['identity'],
            campaign_sha256=sha(self.directory/'campaign.json'),
            deployment_sha256=sha(self.directory/'deployment.json'), case_count=count)

    def state(self, status):
        atomic_json(self.directory/'dispatcher.json', dict(campaign_id=self.campaign['identity'], status=status))

    def case(self, index, status='verified-complete'):
        atomic_json(self.directory/'cases'/(str(index)+'.json'),
            dict(index=index, logical_id=self.campaign['jobs'][index]['logical_id'], status=status))

    def finish(self):
        for index in range(len(self.campaign['jobs'])):
            self.case(index)
        self.state('complete')


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(); self.addCleanup(self.temporary.cleanup)
        self.source = Source(self.temporary.name)
        self.policy = dict(admission_sources={'source':self.source.spec})
        self.complete = [dict(source='source', state='complete')]
        self.before = [dict(source='source', state='not-complete')]

    def test_verified_completion_switches_gates_and_pause_never_unlocks_gpu(self):
        gates = AdmissionGates(self.policy)
        self.assertFalse(gates.allows(self.complete)); self.assertTrue(gates.allows(self.before))
        self.source.state('paused')
        self.assertFalse(gates.allows(self.complete))
        self.source.finish()
        self.assertTrue(gates.allows(self.complete)); self.assertFalse(gates.allows(self.before))
        atomic_json(self.source.directory/'pause.json', dict(reason='operator review'))
        self.assertFalse(gates.allows(self.complete))

    def test_complete_requires_every_exact_case_and_cache_detects_removed_records(self):
        gates = AdmissionGates(self.policy)
        self.source.state('complete')
        with self.assertRaisesRegex(ValueError, 'missing or extra'):
            gates.allows(self.complete)
        self.source.finish(); self.assertTrue(gates.allows(self.complete))
        (self.source.directory/'cases/0.json').unlink()
        with self.assertRaisesRegex(ValueError, 'missing or extra'):
            gates.allows(self.complete)

    def test_missing_or_modified_source_cannot_open_inverse_gate(self):
        gates = AdmissionGates(self.policy); self.assertTrue(gates.allows(self.before))
        self.source.state('unknown')
        with self.assertRaisesRegex(ValueError, 'unknown state'):
            gates.allows(self.before)
        self.source.state('running')
        atomic_json(self.source.directory/'campaign.json', sealed(dict(self.source.campaign, extra='changed')))
        with self.assertRaisesRegex(ValueError, 'Pinned'):
            gates.allows(self.before)
        (self.source.directory/'campaign.json').unlink()
        with self.assertRaises(FileNotFoundError):
            gates.allows(self.before)

    def test_terminal_case_is_exact_and_requires_a_durable_terminal_outcome(self):
        gate=[dict(source='source', state='case-terminal', case_index=0,
                   logical_id=self.source.campaign['jobs'][0]['logical_id'])]
        validate_gates(dict(admission_gates=gate), self.policy)
        gates=AdmissionGates(self.policy)
        self.assertFalse(gates.allows(gate))
        self.source.case(0, 'running'); self.assertFalse(gates.allows(gate))
        self.source.case(0, 'failed'); self.assertTrue(gates.allows(gate))
        gate[0]['logical_id']='f'*64
        with self.assertRaisesRegex(ValueError, 'another scientific case'):
            gates.allows(gate)

    def test_gate_policy_rejects_unknown_sources_and_executable_or_extra_fields(self):
        for gate in [dict(source='unknown', state='complete'), dict(source='source', state='eval'),
                     dict(source='source', state='complete', command='anything')]:
            with self.assertRaises(ValueError):
                validate_gates(dict(admission_gates=[gate]), self.policy)

    def test_scheduler_switch_preserves_running_cpu_and_cancels_only_unclaimed_pending(self):
        with tempfile.TemporaryDirectory() as directory:
            scheduler=Scheduler(directory); scheduler.policy.update(self.policy)
            cpu,gpu=scheduler.campaign['execution']['pools']
            cpu['admission_gates']=self.before; gpu['admission_gates']=self.complete
            dispatcher=Dispatcher(scheduler,scheduler.campaign_id)
            dispatcher.tick()
            self.assertEqual(len(scheduler.live),2)
            self.assertTrue(all('-cpu-' in row['name'] for row in scheduler.live.values()))
            records=read_json(scheduler.root/'dispatch/submissions.json')['candidates']
            token,record=next(iter(records.items())); job_id=record['slurm_job_id']
            scheduler.live[job_id]['state']='RUNNING'
            scheduler.claim(0,token,job_id,status='running')
            self.source.finish(); state=dispatcher.tick()
            self.assertIn(job_id,scheduler.live)
            self.assertEqual(len(scheduler.live),3)
            self.assertEqual(sum('-gpu-' in row['name'] for row in scheduler.live.values()),2)
            self.assertFalse(next(q for q in state['pools'] if q['backend']=='cpu')['admission_open'])

    def test_candidate_rechecks_gate_after_scheduler_admission_before_any_claim(self):
        fixture=test_auto_execution.AutoExecutionTest(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        policy=deepcopy(fixture.profile['deployment']); policy.pop('identity')
        policy.update(self.policy)
        module=Path(__file__).resolve().parents[1]/'cameo_glue_bridge/admission.py'
        policy['bridge_sources']['admission.py']=sha(module)
        fixture.profile['deployment']=sealed(policy)
        fixture.profile['layout_runtime']['pools'][0]['admission_gates']=self.before
        fixture.profile['layout_runtime']['pools'][1]['admission_gates']=self.complete
        fixture.prepared()
        # The CPU opportunity was admitted while source was running. It starts
        # after completion, so no logical case or native process may be claimed.
        self.source.finish()
        result=fixture.candidate('cpu','1'*64,101)
        self.assertEqual(result['reason'],'admission-gate-closed')
        self.assertEqual(result['native_invocations'],0)
        directory=fixture.catalog.directory(fixture.campaign['identity'])
        self.assertFalse(list((directory/'cases').glob('*.json')))
        self.assertEqual(fixture.candidate('a30','2'*64,102)['status'],'verified-complete')
        self.assertEqual(test_auto_execution.NativeFixture.calls,1)


if __name__ == '__main__':
    unittest.main()
