"""Head recovery safety using real outage identities and isolated local files."""
import hashlib
import os
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from cameo_glue_bridge.contracts import atomic_json, identity, read_json, sealed, sha
from cameo_glue_bridge.head_supervisor import HeadSupervisor, monitor_lock


# The six allocations lost in the simultaneous HD2/HD3 reboot on 2026-11-20.
# Keep the observed identities here, rather than depending on ignored ops output.
OUTAGE = (
    (916, '5016', 'hel-hd2', '2026-11-20T08:15:49.133189+00:00', 'cuda-m6000-hd2',
     '498f253b6601f49d15efba6fa1d5671dc601760d00dc78e502a3da4da19fb368',
     'e1e44ef96c9f3e40a639a27b2218d322273fd06e5257206f1907cc3dba56c3b3',
     '0ce0c38e4e7943017793954993443f820242aa5c88ff66a42c7639e0f1d55466',
     'f77fd172f6285058da0a7c9c1d002d3af8f028ab59fc252f82956b8e8786353a'),
    (925, '5025', 'hel-hd3', '2026-11-20T08:43:43.142287+00:00', 'cuda-m6000-hd3',
     '873692b36222ac794d602852472ffdf545790681d4b1316c744def1ceb3b91cd',
     'bed71ed44e2fbdab196a7bd87245681825dc738f505b6eb3b7c6f6c56bdd8ccd',
     '318a7ee60ce47f282a0464109c3a117715123c1d6b9eda148f0de808cfab1245',
     'fc7ead84ecb1873ae0991a37247b382d9643cc1e2d2c798a75358274d67795ad'),
    (55, '4831', 'hel-hd2', '2026-11-19T22:45:46.566908+00:00', 'cpu-hd2-slot0',
     '25021b25ba06d922dc81f3c669db60a0d8018ffbdc61cf60f09c3c9070a426a5',
     'e3dd6ac42582d3ba2e0ee1d9c75130169f0199b2f5ca40010980ea209c112878',
     '90a410bc708e27fb210fbe0b91cf7bfb546fcd5c470279e6ae6cdcc550d73b00',
     'ffae8417980d6e80678fd99a9c3086a274179cd23dd1f76db30b5f1ba69fd673'),
    (59, '4908', 'hel-hd2', '2026-11-20T03:07:52.969261+00:00', 'cpu-hd2-slot1',
     'b8a61194fdea79ee7443997f4d72a30f8c1bd20498334cecc131378949d17c63',
     '8d1f663b4a59ec8d840514a8ec465e3ee57a6c1f10c7d351dbd37c54cd08ad0a',
     '456d41440e7504b88c9bf9a63732d3ced6844522e5f07777eabb17a3206f185b',
     'c00cadfc1d6a4e74fa20d41d557a9d703ffce9f64661187bb87eead0e004ca22'),
    (64, '4980', 'hel-hd3', '2026-11-20T06:22:08.794604+00:00', 'cpu-hd3-slot1',
     'f8cf249a4c721d1eb6cb24addfec0254b9abc0204d993a47e0f97758f6481287',
     '98182f2211e17d5848937618d4a91959a51a5abc250ed641fa1a639a4cc9a00b',
     'fc016fcd8a6298a920358817d405bfb82fdbf8dd3b20e58b1d43d3da9d8083c6',
     'b779f4a20cb4a4b9445a76ee96c9ad4f89df44faa8604be72d782e6cc06db4a2'),
    (67, '5000', 'hel-hd3', '2026-11-20T07:22:49.868381+00:00', 'cpu-hd3-slot0',
     'e6c91b8d980c61da0d7c5e84c4f20766617a566bc2223b9c1a6e2b5a4d65987b',
     '92672c69be3689ea3214ccfaf032efc6fe8f77a9c1bb72dc019204d213234696',
     '3836056169e97c1384a7dca2d37b561675281dd4ee73171e1bf0a199aadebe46',
     '1974246b7b4edfc1721cede80567002e7b27a2272c64d3fd17de08ea00138909'),
)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


class ClusterFixture:
    """Slurm observations and launch boundary; no actual commands or processes."""
    def __init__(self, root):
        self.root = Path(root)
        self.live = {}
        self.commands = []
        self.launches = []
        self.alive = set()
        self.supervisor_alive = True
        self.boot = {'hel-hd2': '2026-11-20T09:04:00+00:00',
                     'hel-hd3': '2026-11-20T09:03:58+00:00'}
        self.module = self.root/'frozen-module'
        (self.module/'cameo_glue_bridge').mkdir(parents=True)
        bridge = self.module/'cameo_glue_bridge/dispatcher.py'
        bridge.write_text('# sealed production bridge fixture\n')
        self.script = self.root/'original_recovery_supervisor.py'
        self.script.write_text('# sealed production supervisor fixture\n')
        self.supervisor_definition = self.root/'original-recovery.json'
        atomic_json(self.supervisor_definition, {'initial_campaign': 'fixture'})
        self.definition = dict(schema='glue-head-supervisor-v1', campaigns=[],
            allowed_nodes=['hel-hd2', 'hel-hd3'],
            supervisor=dict(argv=['/usr/bin/python3', str(self.script), str(self.supervisor_definition)],
                module_root=str(self.module), completion_path=str(self.root/'join-complete.json'),
                pins={str(self.script):sha(self.script),
                      str(self.supervisor_definition):sha(self.supervisor_definition)}))

    def campaign(self, name, rows=(), *, healthy=0, role='dispatcher'):
        directory = self.root/name
        (directory/'cases').mkdir(parents=True)
        (directory/'dispatch/claims').mkdir(parents=True)
        for lock_name in ('.catalog.lock','.dispatcher.lock','.claim.lock'):
            (directory/lock_name).touch()
        count = max([r[0]+1 for r in rows]+[healthy+1])
        pools = sorted({r[4] for r in rows} | {'cpu-healthy', 'cuda-a30'})
        jobs = [dict(logical_id=digest(name+str(i)), request_sha256=digest('request'+str(i)),
                     request=dict(run_id='run-'+str(i), eligible_pools=pools)) for i in range(count)]
        records = []
        for index, job_id, host, started, pool, token, logical, canonical, request in rows:
            jobs[index].update(logical_id=logical, request_sha256=canonical)
            records.append(dict(index=index, status='running', logical_id=logical,
                slurm_job_id=job_id, candidate_token=token, canonical_request_identity=canonical,
                request_identity=request, hostname=host+'.radhsv.com', started_utc=started, pool_id=pool))
        for i in range(healthy):
            token = digest(name+'live'+str(i)); job_id = str(6000+len(self.live))
            records.append(dict(index=i, status='running', logical_id=jobs[i]['logical_id'],
                canonical_request_identity=jobs[i]['request_sha256'], request_identity=digest(token),
                candidate_token=token, slurm_job_id=job_id, hostname='hel-node1',
                pool_id='cpu-healthy', started_utc='2026-11-20T10:00:00+00:00'))
            self.live[job_id] = ('RUNNING', name, token)
        # A verified result must remain byte-for-byte intact during recovery.
        completed_index = count-1
        while any(r['index']==completed_index for r in records):
            completed_index += 1
        while len(jobs) <= completed_index:
            i=len(jobs); jobs.append(dict(logical_id=digest(name+str(i)),
                request_sha256=digest('request'+str(i)),
                request=dict(run_id='run-'+str(i), eligible_pools=pools)))
        atomic_json(directory/'cases'/f'{completed_index}.json',
                    dict(index=completed_index, status='verified-complete', logical_id=jobs[completed_index]['logical_id']))
        policy = sealed(dict(schema='cameo-glue-deployment-v1', bridge_sources={'dispatcher.py':sha(self.module/'cameo_glue_bridge/dispatcher.py')},
            approved_releases=[], archive_root=str(self.root/('archive-'+name))))
        campaign = sealed(dict(deployment_id=policy['identity'], jobs=jobs,
            execution=dict(pools=[dict(id=p) for p in pools])))
        atomic_json(directory/'campaign.json', campaign)
        atomic_json(directory/'deployment.json', policy)
        pid=100+len(self.definition['campaigns'])
        atomic_json(directory/'dispatcher.json', dict(status='running' if healthy else 'requires-review', pid=pid,
            updated_utc='2026-11-20T09:04:45+00:00',
            error=('SubmissionUncertain: Claimed allocation disappeared without a verified outcome for case '
                   +str(rows[0][0])) if rows else None))
        if healthy: self.alive.add(pid)
        candidates = {}
        for row in records:
            atomic_json(directory/'cases'/f"{row['index']}.json", row)
            (directory/'cases'/f"{row['index']}.lock").touch()
            token=row['candidate_token']
            candidates[token] = dict(token=token, status='submitted', slurm_job_id=row['slurm_job_id'], pool_id=row['pool_id'],
                exact_job_name='cg-'+campaign['identity'][:24]+'-'+row['pool_id'],
                comment='cg:'+campaign['identity']+':'+token)
            if row['slurm_job_id'] not in self.live:
                candidates[token].update(status='finished',scheduler_state=None,
                    observed_finished_utc='2026-11-20T09:04:40+00:00')
            atomic_json(directory/'dispatch/claims'/(token+'.json'),
                        {k:row[k] for k in ('index','logical_id','candidate_token','slurm_job_id')})
            if row['slurm_job_id'] in self.live:
                self.live[row['slurm_job_id']] = ('RUNNING', candidates[token]['exact_job_name'], candidates[token]['comment'])
        atomic_json(directory/'dispatch/submissions.json', dict(candidates=candidates))
        atomic_json(directory/'dispatch/claim-cursors.json', {p:len(jobs) for p in pools})
        self.definition['campaigns'].append(dict(name=name, campaign_id=campaign['identity'], directory=str(directory),
            module_root=str(self.module), python='/usr/bin/python3', campaign_sha256=sha(directory/'campaign.json'),
            deployment_sha256=sha(directory/'deployment.json'), launch_role=role))
        return directory

    def command(self, argv):
        self.commands.append(argv)
        if argv[0]=='squeue':
            return '\n'.join('|'.join([job, state, str(os.getuid()), name, comment])
                             for job,(state,name,comment) in self.live.items())
        if argv[:3]==['scontrol','show','node']:
            return 'NodeName='+argv[3]+' BootTime='+self.boot[argv[3]]+' State=MIXED'
        raise AssertionError('Unexpected mutation/command: '+repr(argv))

    def process_alive(self, pid, required_args):
        return self.supervisor_alive if pid is None else pid in self.alive

    def launch(self, argv, *, env, cwd, log):
        self.launches.append((argv, env, cwd, log))
        return dict(pid=900+len(self.launches))

    def monitor(self):
        return HeadSupervisor(self.definition, self.root/'monitor', command=self.command,
            process_alive=self.process_alive, launch=self.launch)

    def product_bytes(self):
        return {str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*')
                if p.is_file() and 'monitor' not in p.relative_to(self.root).parts}

    def late_child(self):
        """A registered child produced by the pinned parent's execution-only rule."""
        parent=self.campaign('baseline',role='recovery-supervisor')
        policy=read_json(parent/'deployment.json')
        policy.update(worker_sha256=digest('native-worker'),campaign_root=str(self.root/'registered'))
        policy=sealed(policy); atomic_json(parent/'deployment.json',policy)
        source=read_json(parent/'campaign.json')
        source.update(schema='cameo-glue-campaign-v1',model={'name':'unchanged-native-bench'},
            input_bundle={'identity':digest('native-inputs')},sampling_design_id=digest('design'),
            resources={'cpus_per_task':1},deployment_id=policy['identity'],
            bridge_identity=identity(policy['bridge_sources']))
        original=source['jobs'][0]
        original['row_index']=0
        original['request'].update(caps={'timeout_s':60,'max_output_bytes':1024},
            bridge_identity=digest('old-bridge'),worker_sha256=digest('old-worker'),
            seed=67329,calibration_sha256=digest('unchanged-calibration'))
        original['request_sha256']=identity(original['request'])
        source=sealed(source)
        source_path=self.root/'source-campaign.json'; atomic_json(source_path,source)
        atomic_json(parent/'campaign.json',source)
        spec=self.definition['campaigns'][0]
        spec.update(campaign_id=source['identity'],campaign_sha256=sha(parent/'campaign.json'),
                    deployment_sha256=sha(parent/'deployment.json'))
        atomic_json(parent/'dispatcher.json',dict(status='complete',pid=100))
        child=deepcopy(source); job=child['jobs'][0]
        job['request'].update(bridge_identity=identity(policy['bridge_sources']),
            worker_sha256=policy['worker_sha256'])
        job['request']['caps']['timeout_s']=259200
        job['request_sha256']=identity(job['request'])
        child=sealed(child)
        native=deepcopy(job['request'])
        for key in ('bridge_identity','worker_sha256','caps','eligible_pools'): native.pop(key,None)
        proof=dict(indices=[0],records=[dict(source_index=0,recovery_index=0,
            logical_id=job['logical_id'],original_request_identity=original['request_sha256'],
            recovery_request_identity=job['request_sha256'],unchanged_native_input_identity=identity(native))])
        campaign_file=parent/'recovery/late-failure-campaign.json'
        proof_file=parent/'recovery/late-failure-proof.json'
        atomic_json(campaign_file,child); atomic_json(proof_file,proof)
        registered=Path(policy['campaign_root'])/child['identity']; registered.mkdir(parents=True)
        atomic_json(registered/'campaign.json',child); atomic_json(registered/'deployment.json',policy)
        atomic_json(registered/'dispatcher.json',dict(status='running',pid=300))
        atomic_json(registered/'dispatch/submissions.json',dict(candidates={}))
        atomic_json(registered/'dispatch/claim-cursors.json',
                    {p['id']:len(child['jobs']) for p in child['execution']['pools']})
        atomic_json(registered/'cases/0.json',dict(index=0,status='verified-complete',logical_id=job['logical_id']))
        self.alive.add(300); self.supervisor_alive=False
        self.definition['supervisor']['followup']=dict(campaign_file=str(campaign_file),proof_file=str(proof_file),
            source_campaign_path=str(source_path),source_campaign_sha256=sha(source_path),
            allowed_source_indices=[0],expected_execution=source['execution'],retry_timeout_s=259200)
        return registered


class HeadSupervisorTest(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory()
        self.cluster=ClusterFixture(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def assert_held(self, directory, before):
        self.assertEqual(self.cluster.product_bytes(), before)
        self.assertEqual(self.cluster.launches, [])
        self.assertTrue((self.cluster.root/'monitor/heartbeat.json').is_file())

    def test_healthy_forty_jobs_do_not_change_campaigns_or_restart_controllers(self):
        self.cluster.campaign('corrected', healthy=20)
        self.cluster.campaign('baseline', healthy=20, role='recovery-supervisor')
        before=self.cluster.product_bytes()
        monitor=self.cluster.monitor()
        for _ in range(2): monitor.poll()
        self.assertEqual(len(self.cluster.live),40)
        self.assert_held(self.cluster.root/'corrected',before)

    def test_six_actual_reboot_losses_retry_only_lost_cases_and_rewind_all_pools(self):
        corrected=self.cluster.campaign('corrected', OUTAGE[:2], healthy=1)
        recovery=self.cluster.campaign('baseline', OUTAGE[2:], healthy=16, role='recovery-supervisor')
        for directory in (corrected,recovery):
            state=read_json(directory/'dispatcher.json'); self.cluster.alive.discard(state['pid'])
            state['status']='requires-review'; atomic_json(directory/'dispatcher.json',state)
        self.cluster.supervisor_alive=False
        for job_id in ('5031','5032','5033','5034'):
            self.cluster.live[job_id]=('PENDING','distinct-existing-job','existing-ticket')
        live_before=dict(self.cluster.live)
        before=self.cluster.product_bytes()
        state=self.cluster.monitor().poll()
        self.assertTrue(state.get('actions'),state)
        for directory,rows in ((corrected,OUTAGE[:2]),(recovery,OUTAGE[2:])):
            cursors=read_json(directory/'dispatch/claim-cursors.json')
            self.assertTrue(all(v<=min(r[0] for r in rows) for v in cursors.values()))
            ledger=read_json(directory/'dispatch/submissions.json')['candidates']
            for row in rows:
                self.assertFalse((directory/'cases'/f'{row[0]}.json').exists())
                self.assertEqual(ledger[row[5]]['status'],'finished')
                archived=list((directory/'reviewed-outages').rglob(f'{row[0]}.json'))
                self.assertEqual(len(archived),1)
                self.assertEqual(read_json(archived[0])['request_identity'],row[8])
        after=self.cluster.product_bytes()
        for path,data in before.items():
            if path.endswith(('campaign.json','deployment.json')) or b'"verified-complete"' in data:
                self.assertEqual(after[path],data)
        self.assertEqual(self.cluster.live,live_before)
        self.assertEqual(sum(row[0]=='RUNNING' for row in self.cluster.live.values()),17)
        self.assertEqual(sum(row[0]=='PENDING' for row in self.cluster.live.values()),4)
        self.assertEqual(len(self.cluster.launches),2)

    def test_live_pending_or_running_old_allocation_blocks_retry(self):
        for live_state in ('PENDING','RUNNING'):
            with self.subTest(state=live_state), tempfile.TemporaryDirectory() as temporary:
                cluster=ClusterFixture(temporary); directory=cluster.campaign('lost',OUTAGE[:1])
                row=OUTAGE[0]; cluster.live[row[1]]=(live_state,'original','original-comment')
                before=cluster.product_bytes(); state=cluster.monitor().poll()
                self.assertTrue(state.get('alerts'),state)
                self.assertEqual(cluster.product_bytes(),before)
                self.assertEqual(cluster.launches,[])

    def test_same_ticket_at_a_different_live_job_id_cannot_spawn_another_attempt(self):
        directory=self.cluster.campaign('lost',OUTAGE[:1])
        row=OUTAGE[0]
        campaign_id=read_json(directory/'campaign.json')['identity']
        self.cluster.live['99999']=('PENDING','existing-copy','cg:'+campaign_id+':'+row[5])
        before=self.cluster.product_bytes(); state=self.cluster.monitor().poll()
        self.assertTrue(state.get('alerts'),state)
        self.assert_held(directory,before)

    def test_missing_allocation_without_newer_boot_stays_reviewed_and_alive(self):
        directory=self.cluster.campaign('lost',OUTAGE[:1])
        self.cluster.boot['hel-hd2']='2026-11-19T09:00:00+00:00'
        before=self.cluster.product_bytes(); monitor=self.cluster.monitor()
        for _ in range(2):
            state=monitor.poll(); self.assertTrue(state.get('alerts'),state)
        self.assert_held(directory,before)

    def test_old_unrelated_review_is_not_excused_by_a_later_worker_reboot(self):
        for review_time,error in (
            ('2026-11-20T08:59:00+00:00',
             'SubmissionUncertain: Claimed allocation disappeared without a verified outcome for case 916'),
            ('2026-11-20T09:04:45+00:00','ValueError: Scientific provenance does not match'),
            ('2026-11-20T09:10:00+00:00',
             'SubmissionUncertain: Claimed allocation disappeared without a verified outcome for case 916')):
            with self.subTest(time=review_time,error=error), tempfile.TemporaryDirectory() as temporary:
                cluster=ClusterFixture(temporary); directory=cluster.campaign('lost',OUTAGE[:1])
                path=directory/'dispatcher.json'; value=read_json(path)
                value.update(updated_utc=review_time,error=error); atomic_json(path,value)
                before=cluster.product_bytes(); state=cluster.monitor().poll()
                self.assertTrue(state.get('alerts'),state)
                self.assertEqual(cluster.product_bytes(),before)
                self.assertEqual(cluster.launches,[])

    def test_late_complete_or_partial_archive_never_starts_duplicate_simulation(self):
        for complete in (False,True):
            with self.subTest(complete=complete), tempfile.TemporaryDirectory() as temporary:
                cluster=ClusterFixture(temporary); directory=cluster.campaign('lost',OUTAGE[:1])
                row=OUTAGE[0]
                archive=Path(read_json(directory/'deployment.json')['archive_root'])/('run-'+str(row[0])+'-'+row[8][:16])
                archive.mkdir(parents=True)
                (archive/'output.bin').write_bytes(b'late scientific output')
                if complete: atomic_json(archive/'receipt.json',dict(status='complete'))
                before=cluster.product_bytes(); state=cluster.monitor().poll()
                self.assertTrue(state.get('alerts'),state)
                self.assertEqual(cluster.product_bytes(),before)
                self.assertEqual(cluster.launches,[])

    def test_campaign_or_worker_pin_mismatch_cannot_be_acknowledged(self):
        for name in ('campaign.json','worker'):
            with self.subTest(pin=name), tempfile.TemporaryDirectory() as temporary:
                cluster=ClusterFixture(temporary); directory=cluster.campaign('lost',OUTAGE[:1])
                if name=='worker':
                    (cluster.module/'cameo_glue_bridge/dispatcher.py').write_text('# changed\n')
                else:
                    value=read_json(directory/name); value['scientific_change']=True; atomic_json(directory/name,sealed(value))
                before=cluster.product_bytes(); state=cluster.monitor().poll()
                self.assertTrue(state.get('alerts'),state)
                self.assertEqual(cluster.product_bytes(),before)
                self.assertEqual(cluster.launches,[])

    def test_claim_ticket_and_science_identity_must_agree_before_any_edit(self):
        for mismatch in ('logical_id','canonical_request_identity','ticket_job','claim_token'):
            with self.subTest(mismatch=mismatch), tempfile.TemporaryDirectory() as temporary:
                cluster=ClusterFixture(temporary); directory=cluster.campaign('lost',OUTAGE[:1])
                row=OUTAGE[0]
                if mismatch in ('logical_id','canonical_request_identity'):
                    path=directory/'cases'/f'{row[0]}.json'; value=read_json(path)
                    value[mismatch]=digest('different scientific input'); atomic_json(path,value)
                elif mismatch=='ticket_job':
                    path=directory/'dispatch/submissions.json'; value=read_json(path)
                    value['candidates'][row[5]]['slurm_job_id']='9999'; atomic_json(path,value)
                else:
                    path=directory/'dispatch/claims'/(row[5]+'.json'); value=read_json(path)
                    value['candidate_token']=digest('different token'); atomic_json(path,value)
                before=cluster.product_bytes(); state=cluster.monitor().poll()
                self.assertTrue(state.get('alerts'),state)
                self.assertEqual(cluster.product_bytes(),before)
                self.assertEqual(cluster.launches,[])

    def test_manual_pause_or_cancel_is_preserved(self):
        for marker in ('pause.json','cancel-request.json'):
            with self.subTest(marker=marker), tempfile.TemporaryDirectory() as temporary:
                cluster=ClusterFixture(temporary); directory=cluster.campaign('lost',OUTAGE[:1])
                atomic_json(directory/marker,dict(requested=True))
                before=cluster.product_bytes(); state=cluster.monitor().poll()
                self.assertTrue(state.get('alerts'),state)
                self.assertEqual(cluster.product_bytes(),before)
                self.assertEqual(cluster.launches,[])

    def test_second_monitor_cannot_take_ownership(self):
        state=self.cluster.root/'monitor'
        with monitor_lock(state):
            with self.assertRaises((RuntimeError,BlockingIOError,ValueError)):
                with monitor_lock(state):
                    self.fail('A second supervisor acquired the same ownership lock')

    def test_orphaned_healthy_late_child_is_attached_without_second_parent(self):
        self.cluster.late_child()
        before=self.cluster.product_bytes(); state=self.cluster.monitor().poll()
        self.assertFalse(state.get('alerts'),state)
        self.assert_held(self.cluster.root/'baseline',before)

    def test_late_child_completion_restarts_original_supervisor_once_for_final_join(self):
        child=self.cluster.late_child(); monitor=self.cluster.monitor()
        self.assertFalse(monitor.poll().get('alerts'))
        self.assertEqual(self.cluster.launches,[])
        self.cluster.alive.remove(300)
        atomic_json(child/'dispatcher.json',dict(status='complete',pid=300))
        state=monitor.poll()
        self.assertFalse(state.get('alerts'),state)
        self.assertEqual(len(self.cluster.launches),1)
        self.assertEqual(self.cluster.launches[0][0],self.cluster.definition['supervisor']['argv'])
        self.cluster.supervisor_alive=True
        self.assertFalse(monitor.poll().get('alerts'))
        self.assertEqual(len(self.cluster.launches),1)


if __name__=='__main__':
    unittest.main()
