"""Durable per-campaign catalog and Slurm adapter, run over SSH on the head.

Slurm owns execution after submission. This module is a short-lived client, not
a service or an optical simulator. Incomplete/ambiguous submissions never cause
an automatic second acquisition.
"""
import argparse
from collections import Counter
import csv
import datetime
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys

from .contracts import (atomic_json, digest, exclusive_lock, identity, read_json,
                        sha, validate_campaign, validate_policy)


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def command(args, *, timeout=30):
    result = subprocess.run(args, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError('Command failed: '+args[0]+': '+result.stderr.strip()[:1000])
    return result.stdout


def admit_gpu(visibility, query, policy, minimum_mb):
    """Do not confuse CUDA's possibly remapped ordinal with nvidia-smi's index.

    An exact scheduler-provided GPU UUID can be matched directly. For numeric
    visibility, accept only a host whose every reported GPU meets the approved
    type and memory requirement. This conservative initial policy is suitable
    for the homogeneous two-A30 node; heterogeneous unresolved binding fails.
    """
    rows=[]
    for row in csv.reader(query.splitlines()):
        if len(row)!=4:raise ValueError('GPU identity/memory inventory is malformed')
        index,uuid,name,memory=(x.strip()for x in row)
        try:memory=int(memory)
        except ValueError:raise ValueError('GPU memory inventory is malformed')
        rows.append(dict(index=index,uuid=uuid,name=name,memory_mb=memory))
    if not rows:raise ValueError('No GPUs reported by the allocated host')
    if visibility.startswith('GPU-'):
        selected=[r for r in rows if r['uuid']==visibility]
        if len(selected)!=1:raise ValueError('Scheduler GPU UUID could not be matched exactly')
        scope='exact scheduler-provided GPU UUID'
    elif visibility.isdecimal():
        selected=rows;scope='conservative all-host-GPU check; CUDA ordinal is not treated as a physical index'
    else:raise ValueError('MIG bindings require a separately verified profile')
    if any(r['name']not in policy['allowed_gpu_names']or r['memory_mb']<minimum_mb for r in selected):
        raise ValueError('Allocated GPU requirements cannot be established for this host/binding')
    return dict(scope=scope,requirements_met=True,minimum_reported_memory_mb=min(r['memory_mb']for r in selected),
                matched_uuid=selected[0]['uuid']if visibility.startswith('GPU-')else None,reported_gpus=rows)


class Catalog:
    def __init__(self, policy, *, module_root=None, run_command=command):
        self.policy = validate_policy(policy)
        self.root = Path(policy['campaign_root'])
        self.module_root = Path(module_root or Path(__file__).resolve().parents[1])
        self.run_command = run_command
        self.admission = None
        if policy.get('admission_sources'):
            from .admission import AdmissionGates
            self.admission = AdmissionGates(policy)
        for name,expected in policy.get('bridge_sources',{}).items():
            if Path(name).name!=name or not name.endswith('.py')or sha(self.module_root/'cameo_glue_bridge'/name)!=expected:
                raise ValueError('Deployed campaign bridge source differs from its sealed policy')

    def directory(self, campaign_id):
        return self.root/digest(campaign_id)

    def load(self, campaign_id):
        return validate_campaign(read_json(self.directory(campaign_id)/'campaign.json'), self.policy)

    def read_campaign(self, campaign_id):
        """Read an older sealed catalog entry without admitting it for execution."""
        directory=self.directory(campaign_id)
        if directory.is_symlink():raise ValueError('Campaign directory cannot be redirected')
        policy=validate_policy(read_json(directory/'deployment.json'))
        for name in ('campaign_root','request_root','archive_root'):
            if policy[name]!=self.policy[name]:raise ValueError('Stored campaign storage root differs')
        campaign=validate_campaign(read_json(directory/'campaign.json'),policy)
        if campaign['identity']!=digest(campaign_id):raise ValueError('Campaign directory identity differs')
        return campaign,policy

    def register(self, campaign):
        validate_campaign(campaign, self.policy)
        if campaign.get('input_bundle'):
            from .staging import verify_staged
            verify_staged(self.policy,campaign['input_bundle'])
        directory = self.directory(campaign['identity'])
        # Avoid a catalog entry redirecting a registered campaign elsewhere.
        if directory.is_symlink(): raise ValueError('Campaign directory cannot be a symlink')
        with exclusive_lock(directory/'.catalog.lock'):
            atomic_json(directory/'campaign.json', campaign, immutable=True)
            atomic_json(directory/'deployment.json', self.policy, immutable=True)
            if not (directory/'summary.json').exists():
                atomic_json(directory/'summary.json',dict(campaign_id=campaign['identity'],model=campaign['model'],
                    native_cases=len(campaign['jobs']),registered_utc=now()),immutable=True)
            (directory/'cases').mkdir(exist_ok=True, mode=0o700)
            (directory/'slurm').mkdir(exist_ok=True, mode=0o700)
            if not (directory/'submissions.json').exists():
                atomic_json(directory/'submissions.json', dict(schema='cameo-glue-submissions-v1', campaign_id=campaign['identity'], chunks={}))
        return dict(campaign_id=campaign['identity'], status='registered', native_cases=len(campaign['jobs']))

    def list(self):
        campaigns=[]
        if self.root.exists():
            for p in sorted(self.root.iterdir()):
                if p.is_dir() and not p.is_symlink() and re.fullmatch('[0-9a-f]{64}',p.name) and (p/'summary.json').is_file():
                    campaigns.append(read_json(p/'summary.json'))
        return dict(schema='cameo-glue-campaign-list-v1',campaigns=campaigns)

    def overview(self):
        result=self.list()
        for campaign in result['campaigns']:
            try:
                status=self.status(campaign['campaign_id'])
                campaign.update(counts=status['counts'],total_cases=status['total_cases'],complete=status['complete'],
                    progress_percent=round(100*status['counts'].get('verified-complete',0)/max(1,status['total_cases']),1),
                    retrievable=status['retrievable'],paused=status.get('paused'),cancel_requested=status.get('cancel_requested',False))
                if status.get('execution'):
                    campaign.update(execution=status['execution'], backend_counts=status.get('backend_counts', {}))
            except Exception as error:campaign.update(status_error=str(error)[:1000],retrievable=False,complete=False,
                counts={},total_cases=campaign.get('native_cases',0),progress_percent=None)
        return result

    def _script(self, directory, offset, cpus=1):
        args = [self.policy['python_executable'], '-m', 'cameo_glue_bridge.remote',
                '--policy', str(directory/'deployment.json'), 'worker',
                '--campaign', directory.name, '--offset', str(offset)]
        # Script is created by trusted code; model fields never become shell code.
        return '#!/bin/sh\nset -eu\nexport PYTHONDONTWRITEBYTECODE=1\nexport OMP_NUM_THREADS='+str(cpus)+'\nexport OPENBLAS_NUM_THREADS='+str(cpus)+'\nexport PYTHONPATH='+shlex.quote(str(self.module_root))+'\nexec '+shlex.join(args)+'\n'

    def submit(self, campaign_id):
        campaign = self.load(campaign_id); directory = self.directory(campaign_id)
        if campaign.get('execution'):
            if self.policy.get('gpu_scheduler_verified') is not True:
                raise ValueError('Automatic CPU/GPU scheduling requires a verified GPU deployment')
            self.start_dispatcher(campaign_id)
            return self.status(campaign_id)
        if campaign['resources'].get('gpus_per_task', 1) and self.policy.get('gpu_scheduler_verified')is False:
            raise ValueError('GPU scheduling is not yet verified for this deployment; administrator setup and a new sealed deployment policy are required')
        if hasattr(signal, 'SIGHUP'): signal.signal(signal.SIGHUP, signal.SIG_IGN)
        with exclusive_lock(directory/'.catalog.lock'):
            if (directory/'cancel-request.json').exists() or (directory/'pause.json').exists():
                raise ValueError('Campaign is paused/cancelled; inspect before any further submission')
            submissions = read_json(directory/'submissions.json')
            resources = campaign['resources']; chunk_size = self.policy['max_array_tasks']
            previous = None
            for number, offset in enumerate(range(0, len(campaign['jobs']), chunk_size)):
                count = min(chunk_size, len(campaign['jobs'])-offset); key = str(number)
                record = submissions['chunks'].get(key)
                if record and record.get('slurm_job_id'):
                    previous = record['slurm_job_id']; continue
                name = 'cg-'+campaign_id+'-'+key
                if record:
                    # Reconcile a dropped SSH reply against the exact job name.
                    # No live match is ambiguous: it may already have completed.
                    lines = self.run_command(['squeue','--noheader','--user='+str(os.getuid()),
                                              '--name='+name,'--format=%F|%j']).splitlines()
                    matches = {row.split('|')[0] for row in lines if row.split('|')[-1] == name}
                    if len(matches) != 1 or not all(re.fullmatch('[0-9]+', x) for x in matches):
                        raise RuntimeError('Submission outcome is ambiguous; automatic resubmission is disabled for chunk '+key)
                    job_id = next(iter(matches)); record.update(slurm_job_id=job_id, recovered_utc=now(), status='submitted')
                    atomic_json(directory/'submissions.json', submissions); previous = job_id; continue
                script = directory/'slurm'/('chunk-'+key+'.sh')
                data = self._script(directory, offset, resources['cpus_per_task'])
                if script.exists() and script.read_text() != data: raise ValueError('Changed generated Slurm script')
                script.write_text(data); script.chmod(0o700)
                args = ['sbatch','--parsable','--job-name='+name,
                        '--partition='+resources['partition'],
                        '--array=0-'+str(count-1)+'%'+str(resources['max_concurrent_jobs']),
                        '--cpus-per-task='+str(resources['cpus_per_task']),
                        '--mem='+str(resources['memory_mb'])+'M',
                        '--time='+str((resources['time_limit_s']+59)//60),
                        '--output='+str(directory/'slurm'/'%A_%a.out'),
                        '--error='+str(directory/'slurm'/'%A_%a.err')]
                if resources.get('gpus_per_task', 1):
                    args.append('--gres=gpu:'+((resources.get('gpu_type')+':') if resources.get('gpu_type') else '')+'1')
                # Dependent chunks prevent each array multiplying the requested
                # concurrency; completed cases remain individually resumable.
                if previous: args.append('--dependency=afterany:'+previous)
                if resources.get('nodes'):args.append('--nodelist='+','.join(resources['nodes']))
                args.append(str(script))
                record = dict(status='submission-pending', offset=offset, count=count, exact_job_name=name,
                              argv=args, script_sha256=sha(script), started_utc=now())
                submissions['chunks'][key] = record
                atomic_json(directory/'submissions.json', submissions)
                raw = self.run_command(args).strip()
                job_id = raw.partition(';')[0]
                if not re.fullmatch('[0-9]+', job_id): raise RuntimeError('Unrecognized sbatch response; preserve pending record')
                record.update(status='submitted', slurm_job_id=job_id, completed_utc=now(), sbatch_reply=raw)
                atomic_json(directory/'submissions.json', submissions); previous = job_id
        return self.status(campaign_id)

    def start_dispatcher(self, campaign_id):
        """Detach only the small user-mode scheduler client, never native work."""
        campaign = self.load(campaign_id); directory = self.directory(campaign_id)
        if not campaign.get('execution'):
            raise ValueError('This campaign does not use automatic compute selection')
        if (directory/'pause.json').exists() or (directory/'cancel-request.json').exists():
            raise ValueError('Campaign is paused/cancelled; inspect before resuming its dispatcher')
        state_path = directory/'dispatcher.json'
        if state_path.exists() and read_json(state_path).get('status') == 'complete':
            return dict(status='already-complete', campaign_id=campaign_id)
        view = self.status(campaign_id)['execution']['dispatcher']
        if view['state'] == 'running':
            return dict(status='already-running', campaign_id=campaign_id, pid=view.get('pid'))
        if not view.get('can_resume'):
            raise ValueError('Dispatcher state requires explicit review before resuming scheduling')
        (directory/'dispatch').mkdir(exist_ok=True, mode=0o700)
        env = dict(os.environ, PYTHONPATH=str(self.module_root), PYTHONDONTWRITEBYTECODE='1')
        args = [self.policy['python_executable'], '-m', 'cameo_glue_bridge.remote', '--policy',
                str(directory/'deployment.json'), 'dispatch', '--campaign', campaign_id]
        with (directory/'dispatch/dispatcher.log').open('ab') as log:
            os.chmod(log.name, 0o600)
            child = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                     cwd=directory, env=env, close_fds=True, start_new_session=True)
        return dict(status='dispatcher-started', pid=child.pid, campaign_id=campaign_id)

    def candidate_command(self, campaign_id, pool_id, sequence, token):
        """Generate one bounded one-case allocation; caller persists its intent."""
        from .contracts import safe_name
        campaign = self.load(campaign_id); directory = self.directory(campaign_id)
        safe_name(pool_id, 'resource pool'); digest(token)
        if type(sequence) is not int or sequence < 0:
            raise ValueError('Candidate sequence must be a nonnegative integer')
        pool = next(p for p in campaign['execution']['pools'] if p['id'] == pool_id)
        resources = pool['resources']
        script = directory/'slurm'/('candidate-'+token+'.sh')
        args = [self.policy['python_executable'], '-m', 'cameo_glue_bridge.remote', '--policy',
                str(directory/'deployment.json'), 'candidate', '--campaign', campaign_id,
                '--pool', pool_id, '--candidate-token', token]
        threads = pool.get('native_affinity', {}).get('threads', resources['cpus_per_task'])
        text = '#!/bin/sh\nset -eu\nexport PYTHONDONTWRITEBYTECODE=1\n'
        text += ''.join('export '+name+'='+str(threads)+'\n' for name in
                        ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'))
        text += 'export PYTHONPATH='+shlex.quote(str(self.module_root))+'\nexec '+shlex.join(args)+'\n'
        if script.exists() and (script.is_symlink() or script.read_text() != text):
            raise ValueError('Immutable candidate script changed')
        if not script.exists():
            with script.open('x') as output:
                output.write(text)
            script.chmod(0o700)
        argv = ['sbatch', '--parsable', '--job-name=cg-'+campaign_id[:24]+'-'+pool_id+'-'+str(sequence),
                '--comment=cg:'+campaign_id+':'+token, '--partition='+resources['partition'],
                '--cpus-per-task='+str(resources['cpus_per_task']), '--mem='+str(resources['memory_mb'])+'M',
                '--time='+str((resources['time_limit_s']+59)//60), '--no-requeue', '--nodes=1',
                '--output='+str(directory/'slurm'/'%j.out'), '--error='+str(directory/'slurm'/'%j.err'),
                ]
        if len(resources['nodes']) == 1:
            argv.append('--nodelist='+resources['nodes'][0])
        else:
            excluded = sorted(set(self.policy['scheduler_nodes']) - set(resources['nodes']))
            if excluded:
                argv.append('--exclude='+','.join(excluded))
        if pool['backend'] == 'cuda':
            argv.append('--gres=gpu:'+((resources.get('gpu_type')+':') if resources.get('gpu_type') else '')+'1')
        if 'nice' in resources:
            argv.append('--nice='+str(resources['nice']))
        argv.append(str(script))
        return argv

    def candidate(self, campaign_id, pool_id, token):
        try:
            return self._candidate(campaign_id, pool_id, token)
        except Exception as error:
            # A rejected allocation must stop the candidate window instead of
            # silently producing an endless stream of failed GPU reservations.
            digest(token); campaign = self.load(campaign_id); directory = self.directory(campaign_id)
            state = dict(status='rejected-before-acquisition', candidate_token=token, pool_id=pool_id,
                         slurm_job_id=os.environ.get('SLURM_JOB_ID'), native_invocations=0,
                         error=type(error).__name__+': '+str(error)[:1000], finished_utc=now())
            with exclusive_lock(directory/'.claim.lock'):
                atomic_json(directory/'dispatch/outcomes'/(token+'.json'), state, immutable=True)
                atomic_json(directory/'pause.json', dict(reason='Candidate admission failed; inspect before further acquisition',
                                                         candidate_token=token, observed_utc=now()))
            return state

    def _candidate(self, campaign_id, pool_id, token):
        """Atomically claim at most ONE scientific case in this allocation."""
        from .execution import resolve_request
        campaign = self.load(campaign_id); directory = self.directory(campaign_id)
        digest(token)
        if not re.fullmatch('[0-9]+', os.environ.get('SLURM_JOB_ID', '')):
            raise ValueError('Candidates require an allocated Slurm job')
        pool = next(p for p in campaign['execution']['pools'] if p['id'] == pool_id)
        resources = pool['resources']
        if os.uname().nodename.split('.')[0] not in resources['nodes']:
            raise ValueError('Allocated host is outside the resource pool eligibility set')
        if os.environ.get('SLURM_CPUS_PER_TASK') != str(resources['cpus_per_task']):
            raise ValueError('Allocated CPU reservation differs from the resource pool')
        hardware = dict(hostname=os.uname().nodename, slurm_job_id=os.environ['SLURM_JOB_ID'],
                        cpus_per_task=resources['cpus_per_task'])
        gpu = None
        if pool['backend'] == 'cuda':
            visibility = os.environ.get('CUDA_VISIBLE_DEVICES', '')
            if not re.fullmatch(r'(?:\d+|GPU-[A-Za-z0-9-]+)', visibility):
                raise ValueError('Scheduler must bind exactly one eligible GPU')
            from .cuda_device import admit_visible_gpu
            gpu = admit_visible_gpu(visibility, pool['allowed_gpu_names'], resources['minimum_gpu_memory_mb'])
            hardware.update(cuda_visible_devices=visibility, gpu_admission=gpu)
        with exclusive_lock(directory/'.claim.lock'):
            if ((directory/'pause.json').exists() or (directory/'cancel-request.json').exists() or
                    (directory/'dispatch/cancelled'/(token+'.json')).exists()):
                return dict(status='cancelled-before-acquisition', candidate_token=token, native_invocations=0)
            # The persisted intent binds the running scheduler job to this exact
            # campaign/pool. It may still be pending while sbatch returns.
            submissions = read_json(directory/'dispatch/submissions.json')
            candidate = submissions['candidates'].get(token, {})
            if candidate.get('pool_id') != pool_id or (candidate.get('slurm_job_id') and
                    str(candidate['slurm_job_id']) != os.environ['SLURM_JOB_ID']):
                raise ValueError('Candidate allocation differs from the durable submission intent')
            if os.environ.get('SLURM_JOB_NAME') != candidate.get('exact_job_name'):
                raise ValueError('Candidate scheduler job name differs from the durable intent')
            if pool.get('native_affinity') is not None:
                slot = candidate.get('pool_slot')
                if type(slot) is not int or not 0 <= slot < pool['max_running_jobs']:
                    raise ValueError('Native affinity requires a valid persisted resource-pool slot')
                hardware['pool_slot'] = slot
            claim_path = directory/'dispatch/claims'/(token+'.json')
            if claim_path.exists():
                claim = read_json(claim_path)
                old_path = directory/'cases'/(str(claim['index'])+'.json')
                if old_path.exists():
                    old = read_json(old_path)
                    if old.get('candidate_token') == token and old['status'] == 'verified-complete':
                        return old
                raise ValueError('This allocation already claimed a case; explicit review is required')
            if pool.get('admission_gates') and not self.admission.allows(pool['admission_gates']):
                return dict(status='no-work', reason='admission-gate-closed',
                            candidate_token=token, native_invocations=0)
            # Recheck under the claim lock: GPU allocations may have consumed
            # work since the dispatcher submitted this CPU opportunity.
            if pool['backend'] == 'cpu' and pool.get('minimum_unclaimed_jobs', 0):
                eligible = sum(pool_id in job['request']['eligible_pools'] and
                               not (directory/'cases'/(str(i)+'.json')).exists()
                               for i, job in enumerate(campaign['jobs']))
                if eligible < pool['minimum_unclaimed_jobs']:
                    return dict(status='no-work', reason='below-cpu-minimum-unclaimed-jobs',
                                candidate_token=token, native_invocations=0, eligible_unclaimed=eligible)
            cursor_path = directory/'dispatch/claim-cursors.json'
            cursors = read_json(cursor_path) if cursor_path.exists() else {}
            start = cursors.get(pool_id, 0)
            chosen = next(((i, campaign['jobs'][i]) for i in range(start, len(campaign['jobs']))
                if pool_id in campaign['jobs'][i]['request']['eligible_pools'] and not (directory/'cases'/(str(i)+'.json')).exists()), None)
            if chosen is None:
                return dict(status='no-work', candidate_token=token, native_invocations=0)
            index, job = chosen
            request = resolve_request(job['request'], pool, hardware=hardware)
            case_path = directory/'cases'/(str(index)+'.json')
            acquisition = dict(candidate_token=token, pool_id=pool_id, backend=pool['backend'],
                               canonical_request_identity=job['request_sha256'])
            atomic_json(claim_path, dict(index=index, logical_id=job['logical_id'], candidate_token=token,
                                        slurm_job_id=os.environ['SLURM_JOB_ID']), immutable=True)
            atomic_json(case_path, dict(index=index, logical_id=job['logical_id'], status='running',
                slurm_job_id=os.environ['SLURM_JOB_ID'], hostname=hardware['hostname'],
                request_identity=identity(request), started_utc=now(), **acquisition), immutable=True)
            cursors[pool_id] = index+1
            atomic_json(cursor_path, cursors)
        with exclusive_lock(directory/'cases'/(str(index)+'.lock')):
            return self._layout_case(campaign, directory, index, job, request, case_path,
                                     resources=resources, acquisition=acquisition, admitted_gpu=gpu)

    def status(self, campaign_id):
        campaign,stored_policy = self.read_campaign(campaign_id); directory = self.directory(campaign_id)
        submissions = read_json(directory/'submissions.json')
        cases = []
        for i, job in enumerate(campaign['jobs']):
            p = directory/'cases'/(str(i)+'.json')
            record = read_json(p) if p.exists() else dict(index=i, logical_id=job['logical_id'], status='pending')
            cases.append(record)
        if campaign.get('execution'):
            return self._automatic_status(campaign, directory, cases)
        chunks = submissions['chunks']; scheduler = None; scheduler_error = None
        live_tasks = {}; live_arrays = set()
        ids = [x['slurm_job_id'] for x in chunks.values() if x.get('slurm_job_id')]
        if ids:
            try:
                scheduler = self.run_command(['squeue','--noheader','--array','--jobs='+','.join(ids),
                                              '--format=%F|%K|%T|%N'])
                for line in scheduler.splitlines():
                    parts=line.split('|')
                    if len(parts)!=4 or not re.fullmatch('[0-9]+',parts[0]):
                        raise ValueError('Unrecognized Slurm array status response')
                    live_arrays.add(parts[0])
                    if re.fullmatch('[0-9]+',parts[1]): live_tasks[(parts[0],int(parts[1]))]=parts[2]
            except Exception as error: scheduler_error = str(error)
        # The per-case recording is authoritative only for sealed terminal data.
        # A killed/lost task may never execute Python's finally block. Reflect
        # that uncertainty instead of leaving stale records "running" forever.
        for record in cases:
            if record['status'] not in ('pending','running'): continue
            index=record['index']; chunk=next((c for c in chunks.values()
                if c.get('offset',0)<=index<c.get('offset',0)+c.get('count',0)),None)
            if not chunk or not chunk.get('slurm_job_id'): continue
            live=live_tasks.get((str(chunk['slurm_job_id']),index-chunk['offset']))
            record=dict(record);cases[index]=record
            if live:
                record['scheduler_state']=live
                if live in ('PENDING','CONFIGURING'): record['status']='queued'
                elif live in ('RUNNING','COMPLETING'): record['status']='running'
                else: record['status']='requires-review';record['reason']='Scheduler reports '+live
            elif scheduler_error:
                record['status']='status-unavailable';record['reason']=scheduler_error
            else:
                record['status']='cancelled-unverified' if (directory/'cancel-request.json').exists() else 'requires-review'
                record['reason']='Task is absent from the live queue without a verified terminal archive; accounting may be unavailable. No automatic retry.'
        counts = dict(Counter(c['status'] for c in cases))
        complete=counts.get('verified-complete',0)==len(cases)
        return dict(schema='cameo-glue-campaign-status-v1', campaign_id=campaign_id, observed_utc=now(),
                    model=campaign['model'], total_cases=len(cases), counts=counts,
                    complete=complete,retrievable=complete and all(j['request'].get('schema')=='glue-layout-worker-request-v1' for j in campaign['jobs']),
                    submissions=chunks, cases=cases, scheduler=scheduler, scheduler_error=scheduler_error,
                    paused=read_json(directory/'pause.json') if (directory/'pause.json').exists() else None,
                    cancel_requested=(directory/'cancel-request.json').exists(),
                    state_authority='Shared campaign catalog plus verified native archives; no laptop/Cameo lifetime dependency')

    def _automatic_status(self, campaign, directory, cases):
        ledger_path = directory/'dispatch/submissions.json'
        ledger = read_json(ledger_path) if ledger_path.exists() else {'candidates': {}}
        candidates = ledger['candidates']
        ids = sorted({str(r['slurm_job_id']) for r in candidates.values()
                      if r.get('slurm_job_id') and r.get('status') not in ('finished', 'cancelled-pending')})
        live, scheduler, scheduler_error = {}, None, None
        if ids:
            try:
                scheduler = self.run_command(['squeue', '--noheader', '--jobs='+','.join(ids), '--format=%i|%T'])
                for line in scheduler.splitlines():
                    parts = line.split('|')
                    if len(parts) != 2 or not re.fullmatch('[0-9]+', parts[0]):
                        raise ValueError('Unrecognized candidate scheduler status')
                    live[parts[0]] = parts[1]
            except Exception as error:
                scheduler_error = str(error)[:1000]
        pool_summary = []
        for pool in campaign['execution']['pools']:
            states = [live.get(str(r.get('slurm_job_id'))) for r in candidates.values() if r['pool_id'] == pool['id']]
            pool_summary.append(dict(id=pool['id'], backend=pool['backend'], resources=pool['resources'],
                pending=sum(s in ('PENDING', 'CONFIGURING') for s in states),
                running=sum(s in ('RUNNING', 'COMPLETING') for s in states),
                completed=sum(c.get('pool_id') == pool['id'] and c['status'] == 'verified-complete' for c in cases)))
        queued_pools = {p['id'] for p in pool_summary if p['pending'] or p['running']}
        for index, case in enumerate(cases):
            if case['status'] == 'pending' and queued_pools & set(campaign['jobs'][index]['request']['eligible_pools']):
                cases[index] = dict(case, status='queued')
            elif case['status'] == 'running':
                state = live.get(str(case.get('slurm_job_id')))
                if state in ('RUNNING', 'COMPLETING'):
                    cases[index] = dict(case, scheduler_state=state)
                elif scheduler_error:
                    cases[index] = dict(case, status='status-unavailable', reason=scheduler_error)
                elif not state:
                    cases[index] = dict(case, status='requires-review',
                        reason='Claimed allocation is absent without a verified terminal archive; no automatic retry')
        state_path = directory/'dispatcher.json'
        dispatch = read_json(state_path) if state_path.exists() else {'status': 'not-started'}
        state = dispatch.get('status', 'unknown')
        if state == 'running' and not self._dispatcher_alive(dispatch.get('pid'), campaign['identity']):
            state = 'stopped'
        recoverable = state in ('not-started', 'stopped')
        safe_cases = all(c['status'] in ('pending', 'queued', 'running', 'verified-complete') for c in cases)
        unknown = any(record.get('status') == 'submission-pending' for record in candidates.values())
        can_resume = (recoverable and safe_cases and not unknown and scheduler_error is None and
                      not (directory/'pause.json').exists() and not (directory/'cancel-request.json').exists())
        dispatch_view = dict(dispatch, state=state, can_resume=can_resume)
        counts = dict(Counter(c['status'] for c in cases)); complete = counts.get('verified-complete', 0) == len(cases)
        return dict(schema='cameo-glue-campaign-status-v1', campaign_id=campaign['identity'], observed_utc=now(),
            model=campaign['model'], total_cases=len(cases), counts=counts, complete=complete,
            retrievable=complete and dispatch.get('status') == 'complete',
            cases=cases, submissions=candidates, scheduler=scheduler, scheduler_error=scheduler_error,
            paused=read_json(directory/'pause.json') if (directory/'pause.json').exists() else None,
            cancel_requested=(directory/'cancel-request.json').exists(),
            backend_counts=dict(Counter(c['backend'] for c in cases if c.get('backend'))),
            execution=dict(mode='auto', dispatcher=dispatch_view, pools=pool_summary),
            state_authority='Shared scientific case claims and verified native archives; detached head dispatcher and Slurm allocations survive local exit')

    @staticmethod
    def _dispatcher_alive(pid, campaign_id):
        if type(pid) is not int or pid < 2:
            return False
        try:
            arguments = (Path('/proc')/str(pid)/'cmdline').read_bytes().split(b'\0')
        except FileNotFoundError:
            return False
        except PermissionError:
            return True  # Uncertainty must never be presented as safe to resume.
        return (b'cameo_glue_bridge.remote' in arguments and b'dispatch' in arguments and
                campaign_id.encode() in arguments)

    def cancel(self, campaign_id):
        campaign = self.load(campaign_id); directory = self.directory(campaign_id)
        if campaign.get('execution'):
            with exclusive_lock(directory/'.claim.lock'):
                atomic_json(directory/'cancel-request.json', dict(campaign_id=campaign_id, requested_utc=now()))
                path = directory/'dispatch/submissions.json'
                records = read_json(path)['candidates'] if path.exists() else {}
                wanted = {str(r['slurm_job_id']): r for r in records.values() if r.get('slurm_job_id')}
                ids = []
                if wanted:
                    output = self.run_command(['squeue', '--noheader', '--user='+str(os.getuid()),
                        '--jobs='+','.join(wanted), '--format=%i|%j|%k'])
                    for line in output.splitlines():
                        parts = line.split('|')
                        if (len(parts) != 3 or parts[0] not in wanted or parts[1] != wanted[parts[0]]['exact_job_name'] or
                                parts[2] != wanted[parts[0]]['comment']):
                            raise ValueError('Live candidate identity differs; refusing unrelated cancellation')
                        ids.append(parts[0])
                if ids:
                    self.run_command(['scancel', *ids])
            return self.status(campaign_id)
        with exclusive_lock(directory/'.catalog.lock'):
            atomic_json(directory/'cancel-request.json', dict(campaign_id=campaign_id, requested_utc=now()))
            state = read_json(directory/'submissions.json')
            wanted={str(r['slurm_job_id']):r['exact_job_name']for r in state['chunks'].values()if r.get('slurm_job_id')}
            ids=[]
            if wanted:
                lines=self.run_command(['squeue','--noheader','--array','--user='+str(os.getuid()),
                    '--jobs='+','.join(wanted),'--format=%F|%j']).splitlines()
                for line in lines:
                    parts=line.split('|')
                    if len(parts)!=2 or parts[0]not in wanted or parts[1]!=wanted[parts[0]]:
                        raise ValueError('Live scheduler identity differs; refusing to cancel a reused or unrelated job ID')
                    if parts[0]not in ids:ids.append(parts[0])
            if ids:self.run_command(['scancel',*ids])
        return self.status(campaign_id)

    def worker(self, campaign_id, offset):
        try:
            return self._worker(campaign_id,offset)
        except Exception as error:
            # Retain admission failures as visible outcomes. A low-memory GPU
            # must not leave a failed Slurm task appearing forever unstarted.
            value=os.environ.get('SLURM_ARRAY_TASK_ID','')
            if not re.fullmatch('[0-9]+',value): raise
            campaign=self.load(campaign_id);index=offset+int(value)
            if not 0<=index<len(campaign['jobs']): raise
            path=self.directory(campaign_id)/'cases'/(str(index)+'.json')
            with exclusive_lock(self.directory(campaign_id)/'cases'/(str(index)+'.lock')):
                if path.exists(): raise
                state=dict(index=index,logical_id=campaign['jobs'][index]['logical_id'],
                    status='rejected-before-acquisition',native_invocations=0,
                    error=type(error).__name__+': '+str(error)[:1000],finished_utc=now())
                atomic_json(path,state)
            return state

    def _worker(self, campaign_id, offset):
        campaign = self.load(campaign_id); directory = self.directory(campaign_id)
        if not os.environ.get('SLURM_JOB_ID') or not re.fullmatch('[0-9]+',os.environ.get('SLURM_ARRAY_TASK_ID','')):
            raise ValueError('Native campaign workers must execute inside an allocated Slurm array task')
        index = offset+int(os.environ['SLURM_ARRAY_TASK_ID'])
        if not 0 <= index < len(campaign['jobs']): raise ValueError('Slurm array index outside immutable case list')
        job = campaign['jobs'][index]; case_path = directory/'cases'/(str(index)+'.json')
        with exclusive_lock(directory/'cases'/(str(index)+'.lock')):
            if case_path.exists():
                old = read_json(case_path)
                if old['status']=='verified-complete': return old
                raise ValueError('Existing native case attempt requires explicit review; no automatic retry')
            if (directory/'pause.json').exists() or (directory/'cancel-request.json').exists():
                return dict(index=index,status='paused-before-acquisition')
            request = dict(job['request'])
            if request.get('schema') == 'glue-layout-worker-request-v1':
                return self._layout_case(campaign, directory, index, job, request, case_path)
            visibility = os.environ.get('CUDA_VISIBLE_DEVICES','')
            if not re.fullmatch(r'(?:\d+|GPU-[A-Za-z0-9-]+|MIG-[A-Za-z0-9/-]+)', visibility):
                raise ValueError('Scheduler must bind exactly one GPU; refusing physical-device selection')
            gpu_query=self.run_command(['nvidia-smi','--query-gpu=index,uuid,name,memory.total','--format=csv,noheader,nounits'])
            gpu=admit_gpu(visibility,gpu_query,self.policy,campaign['resources']['minimum_gpu_memory_mb'])
            if sha(self.policy['worker_path']) != self.policy['worker_sha256']:
                raise ValueError('Native worker source changed')
            request['cuda_visible_devices'] = visibility
            # A transport-only GPU binding changes the request identity, not its
            # scientific XML, named physical seeds or native software closure.
            attempt = directory/'cases'/(str(index)+'-attempt')
            attempt.mkdir(mode=0o700,exist_ok=False)
            request_path = attempt/'native-request.json'; atomic_json(request_path,request,immutable=True)
            state = dict(index=index, logical_id=job['logical_id'], mode=job['mode'], status='running',
                         slurm_job_id=os.environ['SLURM_JOB_ID'], array_task_id=os.environ['SLURM_ARRAY_TASK_ID'],
                         hostname=os.uname().nodename, cuda_visible_devices=visibility, started_utc=now(),
                         gpu_admission=gpu,
                         request_identity=identity(request),request_sha256=sha(request_path))
            atomic_json(case_path,state)
            try:
                with (attempt/'worker.log').open('xb') as log:
                    proc = subprocess.run([self.policy['python_executable'],self.policy['worker_path'],str(request_path)],
                                          stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                                          timeout=campaign['resources']['time_limit_s']-15)
                # Reuse the already validated native worker's archive verifier;
                # do not implement a weaker second archive admission path.
                import importlib.util
                spec = importlib.util.spec_from_file_location('cameo_bound_native_worker',self.policy['worker_path'])
                module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
                archive = Path(request['archive_root'])/(request['run_id']+'-'+identity(request)[:16])
                receipt = module.resume_archive(archive,identity(request),sha(request_path))
                good = proc.returncode==0 and receipt['execution_status']=='complete'
                state.update(status='verified-complete' if good else 'failed', returncode=proc.returncode,
                             archive=str(archive), receipt_sha256=sha(archive/'transport-receipt.json'),
                             native_execution_status=receipt['execution_status'])
                if not good:
                    atomic_json(directory/'pause.json',dict(index=index,
                        reason='Native execution failed; retained outputs require review before further acquisition',observed_utc=now()))
            except BaseException as error:
                state.update(status='requires-review',error=type(error).__name__+': '+str(error)[:1000])
                # Failure to verify stage-out must stop further acquisition,
                # preserving worker-owned scratch for explicit recovery.
                atomic_json(directory/'pause.json',dict(index=index,reason='Native execution/archive verification requires review',observed_utc=now()))
            finally:
                state['finished_utc']=now(); atomic_json(case_path,state)
            return state

    def _layout_case(self, campaign, directory, index, job, request, case_path, *, resources=None,
                     acquisition=None, admitted_gpu=None):
        """Called with the same durable case lock as legacy native work."""
        if sha(self.policy['worker_path']) != self.policy['worker_sha256']:
            raise ValueError('Generic worker source changed')
        resources = resources or campaign['resources']
        gpu = admitted_gpu
        if request['backend'] == 'cuda' and gpu is None:
            visibility = os.environ.get('CUDA_VISIBLE_DEVICES', '')
            if not re.fullmatch(r'(?:\d+|GPU-[A-Za-z0-9-]+)', visibility):
                raise ValueError('Scheduler must bind exactly one GPU')
            from .cuda_device import admit_visible_gpu
            gpu = admit_visible_gpu(visibility, self.policy['allowed_gpu_names'], resources['minimum_gpu_memory_mb'])
        state = dict(index=index, logical_id=job['logical_id'], layout_id=job['layout_id'], status='running',
                     slurm_job_id=os.environ['SLURM_JOB_ID'], array_task_id=os.environ.get('SLURM_ARRAY_TASK_ID'),
                     backend=request['backend'], request_identity=identity(request),
                     hostname=os.uname().nodename, gpu_admission=gpu, started_utc=now())
        state.update(acquisition or {})
        if gpu:
            names = {item['name'] for item in gpu['reported_gpus']}
            state.update(gpu_name=next(iter(names)) if len(names) == 1 else None, gpu_uuid=gpu['matched_uuid'])
        atomic_json(case_path, state)
        try:
            from .layout_worker import run
            result = run(request, self.policy)
            receipt = result['receipt']
            cancelled = receipt['execution_status'] == 'interrupted' and (directory/'cancel-request.json').exists()
            state.update(status='verified-complete' if receipt['execution_status']=='complete' else 'cancelled' if cancelled else 'failed',
                         archive=result['archive'], receipt_sha256=sha(Path(result['archive'])/'receipt.json'),
                         native_execution_status=receipt['execution_status'])
            if state['status'] not in ('verified-complete', 'cancelled'):
                atomic_json(directory/'pause.json', dict(index=index, reason='Generic native case failed; outputs retained for review', observed_utc=now()))
        except BaseException as error:
            state.update(status='requires-review', error=type(error).__name__+': '+str(error)[:1000])
            atomic_json(directory/'pause.json', dict(index=index, reason='Generic archive/execution requires review', observed_utc=now()))
        finally:
            state['finished_utc'] = now(); atomic_json(case_path, state)
        return state


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--policy',required=True,type=Path)
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('register')
    sub.add_parser('list')
    sub.add_parser('overview')
    sub.add_parser('stage')
    for name in ('submit','status','cancel','worker','dispatch','candidate'):
        p=sub.add_parser(name);p.add_argument('--campaign',required=True)
        if name=='worker': p.add_argument('--offset',type=int,required=True)
        if name=='candidate':
            p.add_argument('--pool',required=True);p.add_argument('--candidate-token',required=True)
    export=sub.add_parser('export');export.add_argument('--campaign',required=True);export.add_argument('--max-bytes',required=True,type=int)
    export.add_argument('--case-start',type=int,default=0);export.add_argument('--case-count',type=int)
    args=parser.parse_args(); catalog=Catalog(read_json(args.policy))
    if args.command=='export':
        from .contracts import positive_int
        from .retrieval import stream_export
        positive_int(args.max_bytes,'retrieval byte limit',1024**4)
        stream_export(catalog,args.campaign,args.max_bytes,sys.stdout.buffer,case_start=args.case_start,case_count=args.case_count)
        return 0
    if args.command=='stage':
        from .staging import stage
        result=stage(catalog.policy)
    elif args.command=='register':
        raw=sys.stdin.read(128*1024*1024+1)
        if len(raw)>128*1024*1024: raise ValueError('Campaign input exceeds 128 MiB')
        result=catalog.register(json.loads(raw))
    elif args.command=='list': result=catalog.list()
    elif args.command=='overview': result=catalog.overview()
    elif args.command=='worker': result=catalog.worker(args.campaign,args.offset)
    elif args.command=='candidate': result=catalog.candidate(args.campaign,args.pool,args.candidate_token)
    elif args.command=='dispatch':
        from .dispatcher import Dispatcher
        result=Dispatcher(catalog,args.campaign).run()
    else: result=getattr(catalog,args.command)(args.campaign)
    print(json.dumps(result,sort_keys=True))
    if args.command in ('worker','candidate'):
        return 0 if result.get('status') in ('verified-complete','no-work','cancelled-before-acquisition') else 2
    return 0


if __name__=='__main__': sys.exit(main())
