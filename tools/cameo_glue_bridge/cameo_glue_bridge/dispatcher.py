"""Small head-side scheduler for interchangeable CPU/CUDA one-case jobs.

This process only schedules work. Native Glue still runs once per Slurm
allocation, so every completed simulation releases its CPU/GPU resources.
The sealed campaign and durable case claims remain the source of truth.
"""
import datetime
import fcntl
import hashlib
import os
from pathlib import Path
import re
import signal
import time

from .contracts import atomic_json, exclusive_lock, read_json, sha


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class SubmissionUncertain(RuntimeError):
    """A scheduler request may have succeeded; never send it a second time."""


class Dispatcher:
    """One bounded CPU/GPU candidate window, independent of client lifetime.

    Catalog supplies sealed campaign loading, command execution, and
    ``candidate_command(campaign_id, pool_id, sequence, token)``. The latter
    generates an ordinary single-case batch script and returns its sbatch argv;
    only this class performs submission and persists its prior intent.
    """

    def __init__(self, catalog, campaign_id, *, clock=time.time, sleep=time.sleep):
        self.catalog = catalog
        if catalog.policy.get('gpu_scheduler_verified') is not True:
            raise ValueError('Automatic CPU/GPU scheduling requires a verified GPU deployment')
        self.campaign_id = campaign_id
        self.campaign = catalog.load(campaign_id)
        execution = self.campaign['execution']
        if execution['strategy'] != 'opportunistic-v1':
            raise ValueError('Dispatcher requires an opportunistic campaign')
        self.pools = execution['pools']
        self.directory = Path(catalog.directory(campaign_id))
        self.state_path = self.directory/'dispatcher.json'
        self.submissions_path = self.directory/'dispatch/submissions.json'
        settings = execution.get('dispatcher', {})
        self.interval = settings.get('poll_interval_s', 10)
        self.cpu_grace = settings.get('cpu_grace_s', 3)
        self.clock, self.sleep = clock, sleep
        self.started_epoch = clock()
        self.stopping = False
        self._case_cache = {}
        self._missing_claims = {}
        self.admission = None
        if catalog.policy.get('admission_sources'):
            from .admission import AdmissionGates
            self.admission = AdmissionGates(catalog.policy)

    def _submissions(self):
        if not self.submissions_path.exists():
            return dict(schema='glue-opportunistic-submissions-v1',
                        campaign_id=self.campaign_id, next_sequence=0, candidates={})
        value = read_json(self.submissions_path)
        if value['campaign_id'] != self.campaign_id or value['schema'] != 'glue-opportunistic-submissions-v1':
            raise ValueError('Dispatcher submissions belong to another campaign')
        return value

    def _save_submissions(self, value):
        atomic_json(self.submissions_path, value)

    def _cases(self):
        cases = {}
        directory = self.directory/'cases'
        if not directory.exists():
            return cases
        # Completed records are immutable execution evidence. Enumerate the
        # directory once and reread only active/new records; avoid one NFS file
        # read for every completed trial at every scheduler poll.
        for path in directory.glob('*.json'):
            if not path.stem.isdecimal():
                raise ValueError('Invalid durable case filename')
            index = int(path.stem)
            if not 0 <= index < len(self.campaign['jobs']):
                raise ValueError('Durable case lies outside the campaign')
            value = self._case_cache.get(index)
            if not value or value['status'] != 'verified-complete':
                value = read_json(path)
            if value.get('index') != index or value.get('logical_id') != self.campaign['jobs'][index]['logical_id']:
                raise ValueError('Claimed case identity differs from the campaign')
            cases[index] = value
        if set(self._case_cache)-set(cases):
            raise ValueError('A durable case claim disappeared; explicit review is required')
        self._case_cache = cases
        return cases

    def _snapshot(self):
        """One user-filtered query; never a loop of commands for each case."""
        output = self.catalog.run_command(['squeue', '--noheader', '--user='+str(os.getuid()),
                                          '--format=%i|%T|%j|%k|%u'])
        result = {}
        for line in output.splitlines():
            if not line.strip():
                continue
            parts = [part.strip() for part in line.split('|')]
            if len(parts) != 5:
                raise ValueError('Unrecognized dispatcher scheduler response')
            job_id, status, name, comment, owner = parts
            # Other campaigns may use array IDs. Our candidates are plain jobs.
            if not job_id.isdecimal():
                continue
            if job_id in result:
                raise ValueError('Duplicate scheduler job identity')
            result[job_id] = dict(job_id=job_id, state=status, name=name, comment=comment, owner=owner)
        return result

    @staticmethod
    def _matches(record, job):
        return (job['name'] == record['exact_job_name'] and job['comment'] == record['comment'])

    def _reconcile(self, submissions, live, cases):
        for token, record in submissions['candidates'].items():
            if record['status'] == 'submission-pending':
                matches = [job for job in live.values() if self._matches(record, job)]
                claims = [case for case in cases.values() if case.get('candidate_token') == token]
                ids = {job['job_id'] for job in matches} | {str(case['slurm_job_id']) for case in claims}
                if len(ids) != 1:
                    raise SubmissionUncertain('Submission outcome needs review for candidate '+token)
                record.update(slurm_job_id=next(iter(ids)), status='submitted', recovered_utc=now())
                self._save_submissions(submissions)
            job_id = record.get('slurm_job_id')
            if job_id and job_id in live:
                if not self._matches(record, live[job_id]):
                    raise SubmissionUncertain('Scheduler job identity changed for candidate '+token)
                record['scheduler_state'] = live[job_id]['state']
            elif job_id and record['status'] not in ('finished', 'cancelled-pending'):
                record.update(status='finished', scheduler_state=None, observed_finished_utc=now())
        self._save_submissions(submissions)

    def _check_claimed_allocations(self, cases, live):
        missing = {}
        for index, case in cases.items():
            if case['status'] != 'running' or not case.get('candidate_token'):
                continue
            if str(case.get('slurm_job_id')) in live:
                continue
            first = self._missing_claims.get(index, self.clock())
            missing[index] = first
            # One poll may race the final case-state write. Recheck its record
            # after a second snapshot before declaring the attempt uncertain.
            if self.clock()-first >= self.interval:
                current = read_json(self.directory/'cases'/(str(index)+'.json'))
                if current['status'] == 'running':
                    raise SubmissionUncertain('Claimed allocation disappeared without a verified outcome for case '+str(index))
        self._missing_claims = missing

    def _cancel_pending(self, records, live):
        if not any(record.get('slurm_job_id') in live for record in records):
            return
        # The worker checks these same token markers under the same claim lock.
        # A batch job may start between squeue and scancel, whose state filter is
        # client-side in Slurm 21.08. Its marker still prevents native acquisition
        # after this lock is released, even before its cancellation signal lands.
        with exclusive_lock(self.directory/'.claim.lock'):
            fresh = self._snapshot()
            selected = []
            for record in records:
                job_id = record.get('slurm_job_id')
                job = fresh.get(job_id)
                claimed = self.directory/'dispatch/claims'/(record['token']+'.json')
                if job and job['state'] == 'PENDING' and self._matches(record, job) and not claimed.exists():
                    atomic_json(self.directory/'dispatch/cancelled'/(record['token']+'.json'),
                                dict(candidate_token=record['token'], slurm_job_id=job_id,
                                     reason='No further eligible acquisition', created_utc=now()))
                    selected.append(job_id)
            if not selected:
                return
            self.catalog.run_command(['scancel', '--state=PENDING', *selected])
            for record in records:
                if record.get('slurm_job_id') in selected:
                    record.update(status='cancelled-pending', cancellation_requested_utc=now())

    def _submit(self, pool, submissions, *, pool_slot=None):
        sequence = submissions['next_sequence']
        token = hashlib.sha256((self.campaign_id+':'+pool['id']+':'+str(sequence)).encode()).hexdigest()
        argv = self.catalog.candidate_command(self.campaign_id, pool['id'], sequence, token)
        if not isinstance(argv, list) or not argv or Path(argv[0]).name != 'sbatch':
            raise ValueError('Candidate command must be explicit sbatch arguments')
        def option(name):
            values = [part[len(name)+1:] for part in argv if part.startswith(name+'=')]
            if len(values) != 1 or not values[0]:
                raise ValueError('Candidate needs one explicit '+name)
            return values[0]
        exact_name, comment = option('--job-name'), option('--comment')
        if comment != 'cg:'+self.campaign_id+':'+token:
            raise ValueError('Candidate comment must identify this exact campaign/token')
        script = Path(argv[-1])
        if script.is_symlink() or not script.is_file():
            raise ValueError('Candidate requires a regular generated batch script')
        record = dict(token=token, pool_id=pool['id'], sequence=sequence,
                      exact_job_name=exact_name, comment=comment, argv=argv,
                      script_sha256=sha(script), status='submission-pending', started_utc=now())
        if pool_slot is not None:
            record['pool_slot'] = pool_slot
        submissions['next_sequence'] += 1
        submissions['candidates'][token] = record
        self._save_submissions(submissions)
        try:
            output = self.catalog.run_command(argv).strip()
        except BaseException:
            # Leave the durable intent intact, including after a killed client
            # or a timeout that happened after the controller accepted the job.
            raise
        job_id = output.partition(';')[0]
        if not re.fullmatch('[0-9]+', job_id):
            raise SubmissionUncertain('Unrecognized sbatch reply for candidate '+token)
        record.update(status='submitted', slurm_job_id=job_id, submitted_utc=now())
        self._save_submissions(submissions)
        return job_id

    def _publish(self, status, cases, pools=None, **extra):
        previous = read_json(self.state_path) if self.state_path.exists() else {}
        state = dict(schema='glue-opportunistic-dispatcher-v1', campaign_id=self.campaign_id,
                     pid=os.getpid(), status=status, started_utc=previous.get('started_utc', now()),
                     started_epoch=previous.get('started_epoch', self.started_epoch), updated_utc=now(),
                     counts=dict(total=len(self.campaign['jobs']), claimed=len(cases),
                                 unclaimed=len(self.campaign['jobs'])-len(cases),
                                 verified_complete=sum(case['status']=='verified-complete' for case in cases.values())),
                     pools=pools or [], **extra)
        atomic_json(self.state_path, state)
        return state

    def tick(self):
        """One bounded pass. Only run while holding the dispatcher lock."""
        submissions, cases = self._submissions(), self._cases()
        live = self._snapshot()
        self._reconcile(submissions, live, cases)
        self._check_claimed_allocations(cases, live)
        records = list(submissions['candidates'].values())
        if (self.directory/'cancel-request.json').exists() or (self.directory/'pause.json').exists():
            self._cancel_pending(records, live); self._save_submissions(submissions)
            return self._publish('cancelled' if (self.directory/'cancel-request.json').exists() else 'paused', cases)
        if len(cases) == len(self.campaign['jobs']) and all(case['status']=='verified-complete' for case in cases.values()):
            self._cancel_pending(records, live); self._save_submissions(submissions)
            return self._publish('complete', cases)
        state = read_json(self.state_path) if self.state_path.exists() else {}
        elapsed = max(0, self.clock()-state.get('started_epoch', self.started_epoch))
        pool_states = []
        # Submit GPU opportunities first; CPU work proceeds concurrently after
        # the optional initial grace. Slurm decides actual resource availability.
        for pool in sorted(self.pools, key=lambda item: item['backend'] != 'cuda'):
            admission_open = (not pool.get('admission_gates')
                              or self.admission.allows(pool['admission_gates']))
            eligible = sum(index not in cases and pool['id'] in job['request']['eligible_pools']
                           for index, job in enumerate(self.campaign['jobs']))
            own = [record for record in records if record['pool_id'] == pool['id']]
            outstanding = [record for record in own if record.get('slurm_job_id') in live]
            pending = sum(live[record['slurm_job_id']]['state']=='PENDING' for record in outstanding)
            running = len(outstanding)-pending
            below_cpu_minimum = pool['backend']=='cpu' and eligible < pool.get('minimum_unclaimed_jobs', 0)
            if not eligible or below_cpu_minimum or not admission_open:
                self._cancel_pending(own, live)
            allowed = max(0, min(pool['max_pending_jobs']-pending,
                                 pool['max_running_jobs']-len(outstanding), eligible-len(outstanding)))
            if not admission_open or below_cpu_minimum or (pool['backend']=='cpu' and elapsed < self.cpu_grace):
                allowed = 0
            occupied = {record['pool_slot'] for record in outstanding if 'pool_slot' in record}
            for _ in range(allowed):
                slot = next(i for i in range(pool['max_running_jobs']) if i not in occupied)
                self._submit(pool, submissions, pool_slot=slot)
                occupied.add(slot)
            pool_states.append(dict(id=pool['id'], backend=pool['backend'], eligible_unclaimed=eligible,
                                    pending=pending, running=running, submitted_this_pass=allowed,
                                    below_cpu_minimum=below_cpu_minimum, admission_open=admission_open))
        self._save_submissions(submissions)
        return self._publish('running', cases, pool_states)

    def run(self, max_iterations=None):
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        with (self.directory/'.dispatcher.lock').open('a+b') as lock:
            os.chmod(lock.name, 0o600)
            try:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return dict(status='already-running', campaign_id=self.campaign_id)
            def stop(signum, frame):
                self.stopping = True
            previous = {sig: signal.signal(sig, stop) for sig in (signal.SIGTERM, signal.SIGINT)}
            try:
                initial = self._cases()
                old = read_json(self.state_path) if self.state_path.exists() else {}
                if (old.get('status') == 'complete' and len(initial) == len(self.campaign['jobs']) and
                        all(case['status']=='verified-complete' for case in initial.values())):
                    return old
                self._publish('running', initial)
                iteration = 0
                while not self.stopping:
                    state = self.tick(); iteration += 1
                    if state['status'] != 'running':
                        return state
                    if max_iterations is not None and iteration >= max_iterations:
                        return self._publish('stopped', self._cases(), reason='bounded-run-finished')
                    self.sleep(self.interval)
                return self._publish('stopped', self._cases(), reason='dispatcher-signal')
            except Exception as error:
                try:
                    cases = self._cases()
                except Exception:
                    cases = self._case_cache
                return self._publish('requires-review', cases, error=type(error).__name__+': '+str(error)[:1500])
            finally:
                for sig, handler in previous.items():
                    signal.signal(sig, handler)
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
