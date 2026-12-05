"""Keep pinned campaign controllers alive and retry only proven reboot losses.

This independent head-node process never cancels allocations, changes Slurm node
state, or edits a campaign, worker, native release, or scientific input. Unknown
failures remain visible in its heartbeat until an operator resolves them.
"""
import argparse
from contextlib import ExitStack, contextmanager
from copy import deepcopy
import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import time

from .contracts import atomic_json, canonical, identity, read_json, sha, verify_seal


LOSS_ERROR = 'SubmissionUncertain: Claimed allocation disappeared without a verified outcome for case '


def command(argv):
    return subprocess.check_output(argv, text=True, stderr=subprocess.PIPE, timeout=30)


def process_alive(pid, required_args):
    """Match exact argv tokens belonging to this Unix user, never substrings."""
    paths = [Path('/proc')/str(pid)] if pid is not None else Path('/proc').iterdir()
    for path in paths:
        if not path.name.isdecimal():
            continue
        try:
            if path.stat().st_uid != os.getuid():
                continue
            args = (path/'cmdline').read_bytes().split(b'\0')
            if all(str(arg).encode() in args for arg in required_args):
                return True
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
    return False


def launch(argv, *, env, cwd, log):
    log.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with log.open('ab') as stream:
        os.chmod(log, 0o600)
        child = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=stream, stderr=stream,
            env=env, cwd=cwd, close_fds=True, start_new_session=True)
    return dict(pid=child.pid)


@contextmanager
def monitor_lock(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (directory/'supervisor.lock').open('a+b') as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def timestamp(text):
    value = datetime.datetime.fromisoformat(text)
    # Slurm's BootTime has no zone: interpret it in the head node's local zone.
    return value.astimezone(datetime.timezone.utc)


def owned_json(path):
    path = Path(path)
    if path.stat().st_uid != os.getuid():
        raise ValueError('State file is not owned by the current user: '+str(path))
    return read_json(path)


class HeadSupervisor:
    def __init__(self, definition, state_directory, *, command=command,
                 process_alive=process_alive, launch=launch):
        if definition.get('schema') != 'glue-head-supervisor-v1':
            raise ValueError('Unsupported head supervisor definition')
        self.definition = deepcopy(definition)
        self.directory = Path(state_directory)
        self.command, self.process_alive, self.launch = command, process_alive, launch
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._validated = False
        self._followup_cache = None

    def _pins(self, spec):
        root = Path(spec['directory'])
        for name, checksum in [('campaign.json', spec['campaign_sha256']),
                               ('deployment.json', spec['deployment_sha256'])]:
            if sha(root/name) != checksum:
                raise ValueError('Pinned campaign/deployment changed: '+str(root/name))
        campaign, policy = verify_seal(owned_json(root/'campaign.json')), verify_seal(owned_json(root/'deployment.json'))
        if campaign['identity'] != spec['campaign_id'] or campaign['deployment_id'] != policy['identity']:
            raise ValueError('Campaign/deployment identity mismatch')
        for name, checksum in policy.get('bridge_sources', {}).items():
            if sha(Path(spec['module_root'])/'cameo_glue_bridge'/name) != checksum:
                raise ValueError('Frozen worker/bridge source changed: '+name)
        for release in policy.get('approved_releases', []):
            for name, key in [('native-bundle.json', 'manifest_sha256'), ('SHA256SUMS', 'checksums_sha256')]:
                if sha(Path(release['path'])/name) != release[key]:
                    raise ValueError('Frozen native release manifest changed')
        return campaign, policy

    def _supervisor_pins(self):
        for path, checksum in self.definition.get('supervisor', {}).get('pins', {}).items():
            if sha(path) != checksum:
                raise ValueError('Original supervisor pin changed: '+path)
        for path, checksum in self.definition.get('wrapper_pins', {}).items():
            if sha(path) != checksum:
                raise ValueError('Independent supervisor pin changed: '+path)

    @staticmethod
    def _manual(root):
        return (root/'pause.json').exists() or (root/'cancel-request.json').exists()

    def _queue(self):
        result = {}
        for line in self.command(['squeue', '--noheader', '--array', '--format=%i|%T|%u|%j|%k']).splitlines():
            fields = line.split('|')
            if len(fields) != 5 or not fields[0].strip():
                raise ValueError('Unrecognized live Slurm response')
            result[fields[0].strip()] = fields[1:]
        return result

    def trusted_followup(self, *, force=False):
        """Follow only the pinned parent's declared child, with identical science."""
        supervisor = self.definition.get('supervisor', {})
        followup = supervisor.get('followup')
        if not followup or not Path(followup['campaign_file']).exists():
            return None
        watched = [Path(followup[k]) for k in ('campaign_file', 'proof_file', 'source_campaign_path')]
        signature = [(str(p), p.stat().st_ino, p.stat().st_mtime_ns, p.stat().st_size) for p in watched]
        if not force and self._followup_cache and self._followup_cache[0] == signature:
            return self._followup_cache[1]
        self._supervisor_pins()
        source_path = Path(followup['source_campaign_path'])
        if sha(source_path) != followup['source_campaign_sha256']:
            raise ValueError('Followup source campaign changed')
        source = verify_seal(owned_json(source_path))
        child = verify_seal(owned_json(followup['campaign_file']))
        proof = owned_json(followup['proof_file'])
        indices = proof['indices']
        if (not indices or len(set(indices)) != len(indices) or indices != sorted(indices)
                or not set(indices) <= set(followup['allowed_source_indices'])):
            raise ValueError('Followup source indices are not the declared subset')
        parent = next(s for s in self.definition['campaigns'] if s['launch_role'] == 'recovery-supervisor')
        initial, policy = self._pins(parent)
        if (child['deployment_id'] != policy['identity'] or child['execution'] != initial['execution']
                or child['resources'] != initial['resources']
                or child['bridge_identity'] != identity(policy['bridge_sources'])
                or len(child['jobs']) != len(indices) or len(proof['records']) != len(indices)):
            raise ValueError('Followup execution/policy differs from its pinned parent')
        for key in ('schema', 'model', 'input_bundle', 'sampling_design_id'):
            if child[key] != source[key]:
                raise ValueError('Followup scientific campaign metadata changed: '+key)
        for row, index in enumerate(indices):
            original, job = source['jobs'][index], child['jobs'][row]
            expected = deepcopy(original)
            expected['row_index'] = row
            request = expected['request']
            request.update(bridge_identity=identity(policy['bridge_sources']), worker_sha256=policy['worker_sha256'])
            request['caps']['timeout_s'] = followup['retry_timeout_s']
            # The pinned author already validates exact backend eligibility.
            # The watcher also requires every declared pool to be a parent pool.
            pools = job['request']['eligible_pools']
            if not pools or not set(pools) <= {p['id'] for p in initial['execution']['pools']}:
                raise ValueError('Followup contains an undeclared execution pool')
            request['eligible_pools'] = pools
            expected['request_sha256'] = identity(request)
            if job != expected:
                raise ValueError('Followup changed a native scientific input')
            record = proof['records'][row]
            if (record['source_index'] != index or record['recovery_index'] != row
                    or record['logical_id'] != job['logical_id']
                    or record['original_request_identity'] != original['request_sha256']
                    or record['recovery_request_identity'] != job['request_sha256']):
                raise ValueError('Followup proof identity differs')
            native = deepcopy(job['request'])
            for key in ('bridge_identity', 'worker_sha256', 'caps', 'eligible_pools'):
                native.pop(key, None)
            if record['unchanged_native_input_identity'] != identity(native):
                raise ValueError('Followup native-input proof differs')
        root = Path(policy['campaign_root'])/child['identity']
        if owned_json(root/'campaign.json') != child or sha(root/'deployment.json') != parent['deployment_sha256']:
            raise ValueError('Declared followup is not registered with its original policy')
        result = dict(parent, name=parent['name']+'-late', directory=str(root), campaign_id=child['identity'], declared_followup=True,
            campaign_sha256=sha(root/'campaign.json'))
        self._followup_cache = (signature, result)
        return result

    def _loss_plan(self, spec, live):
        root = Path(spec['directory'])
        campaign, policy = self._pins(spec)
        self._supervisor_pins()
        if spec.get('declared_followup'):
            if self.trusted_followup(force=True) != spec:
                raise ValueError('Declared followup changed before recovery')
        if self._manual(root):
            raise ValueError('Manual pause/cancel requires operator action')
        state = owned_json(root/'dispatcher.json')
        if (state.get('status') != 'requires-review' or not state.get('error', '').startswith(LOSS_ERROR)
                or not re.fullmatch(r'[0-9]+', state['error'][len(LOSS_ERROR):])):
            raise ValueError('Controller failure is not a confirmed missing-allocation review')
        reviewed = timestamp(state['updated_utc'])
        if self.process_alive(state.get('pid'), ['cameo_glue_bridge.remote', spec['campaign_id']]):
            raise ValueError('Controller is still alive')
        ledger = owned_json(root/'dispatch/submissions.json')
        if any(t.get('status') == 'submission-pending' for t in ledger['candidates'].values()):
            raise ValueError('An uncertain scheduler submission requires review')
        rows, hashes, boots = [], {}, {}
        for path in (root/'cases').glob('*.json'):
            case = owned_json(path)
            if case.get('status') != 'running' or str(case.get('slurm_job_id')) in live:
                continue
            index, token = case['index'], case['candidate_token']
            if not re.fullmatch('[0-9a-f]{64}', token):
                raise ValueError('Lost claim token is malformed')
            if path.name != str(index)+'.json' or not 0 <= index < len(campaign['jobs']):
                raise ValueError('Claim index differs from its file')
            node = case['hostname'].split('.')[0]
            if node not in self.definition['allowed_nodes']:
                raise ValueError('Lost allocation host is outside the reviewed worker list')
            if node not in boots:
                text = self.command(['scontrol', 'show', 'node', node, '-o'])
                match = re.search(r'\bBootTime=(\S+)', text)
                if match is None:
                    raise ValueError('Worker BootTime is unavailable')
                boots[node] = match.group(1)
            boot = timestamp(boots[node])
            # A later unrelated reboot must never reinterpret an earlier error.
            if not (timestamp(case['started_utc']) < boot <= reviewed
                    and (reviewed-boot).total_seconds() <= 180):
                raise ValueError('Review timing does not prove this allocation was lost at the worker reboot')
            ticket = ledger['candidates'][token]
            claim_path = root/'dispatch/claims'/(token+'.json')
            claim = owned_json(claim_path)
            # Durable acquisition files intentionally contain only these four
            # fields; the case and pinned manifest supply the remaining proof.
            keys = ('index', 'logical_id', 'candidate_token', 'slurm_job_id')
            if (any(claim.get(k) != case.get(k) for k in keys)
                    or str(ticket.get('slurm_job_id')) != str(case['slurm_job_id'])
                    or ticket.get('pool_id') != case['pool_id']
                    or ticket.get('status') not in ('submitted', 'claimed', 'finished')):
                raise ValueError('Lost claim/ticket identity differs')
            if ticket.get('comment') != 'cg:'+spec['campaign_id']+':'+token:
                raise ValueError('Lost scheduler ticket provenance differs')
            if any(fields[-1].strip() == ticket['comment'] for fields in live.values()):
                raise ValueError('The lost ticket still has a live scheduler allocation')
            job = campaign['jobs'][index]
            if job['logical_id'] != case['logical_id'] or job['request_sha256'] != case['canonical_request_identity']:
                raise ValueError('Lost case scientific identity differs')
            archive = Path(policy['archive_root'])/(job['request']['run_id']+'-'+case['request_identity'][:16])
            if archive.exists() or archive.is_symlink():
                raise ValueError('A late or partial archive exists; verify it instead of rerunning')
            rows.append(dict(index=index, token=token, job_id=str(case['slurm_job_id']),
                eligible_pools=job['request']['eligible_pools']))
            hashes[str(path)] = sha(path)
            hashes[str(claim_path)] = sha(claim_path)
        if not rows or int(state['error'][len(LOSS_ERROR):]) not in {r['index'] for r in rows}:
            raise ValueError('The controller review is not explained by the proven lost attempts')
        for path in (root/'dispatcher.json', root/'dispatch/submissions.json', root/'dispatch/claim-cursors.json'):
            hashes[str(path)] = sha(path)
        return dict(campaign_id=spec['campaign_id'], rows=sorted(rows, key=lambda r:r['index']),
            hashes=hashes, boots=boots)

    def _recover(self, spec, reviewed):
        root = Path(spec['directory'])
        with ExitStack() as stack:
            for path in [root/'.catalog.lock', root/'.dispatcher.lock', root/'.claim.lock']+[
                    root/'cases'/(str(r['index'])+'.lock') for r in reviewed['rows']]:
                stream = stack.enter_context(path.open('a+b'))
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            current = self._loss_plan(spec, self._queue())
            if current != reviewed:
                raise ValueError('Reboot recovery observations changed before lock acquisition')
            event_id = 'worker-reboot-'+identity(reviewed)[:24]
            event = root/'reviewed-outages'/event_id
            event.mkdir(parents=True, mode=0o700, exist_ok=False)
            atomic_json(event/'review.json', reviewed, immutable=True)
            paths = [root/'dispatch/submissions.json', root/'dispatch/claim-cursors.json', root/'dispatcher.json']
            originals = {p:p.read_bytes() for p in paths}
            moved = []
            try:
                ledger, cursors, state = (owned_json(p) for p in paths)
                for row in reviewed['rows']:
                    source = root/'cases'/(str(row['index'])+'.json')
                    target = event/source.name
                    source.rename(target)
                    moved.append((source, target))
                    ledger['candidates'][row['token']].update(status='finished', reviewed_outage=event_id,
                        reviewed_lost_job_id=row['job_id'])
                    for pool in row['eligible_pools']:
                        cursors[pool] = min(cursors.get(pool, 0), row['index'])
                state.update(status='stopped', review_acknowledgment=event_id,
                    reason='Proven worker reboot; original scientific inputs unchanged')
                for path, value in zip(paths, (ledger, cursors, state)):
                    atomic_json(path, value)
                self._pins(spec)
            except BaseException:
                for path, data in originals.items():
                    atomic_json(path, json.loads(data))
                for source, target in reversed(moved):
                    target.rename(source)
                raise
        return dict(action='retry-proven-reboot-loss', campaign_id=spec['campaign_id'],
            indices=[r['index'] for r in reviewed['rows']], journal=str(event))

    def _start(self, spec, supervisor=False):
        key = 'recovery-supervisor' if supervisor else spec['campaign_id']
        state_path = Path(spec['directory'])/'dispatcher.json'
        fingerprint = sha(state_path) if state_path.exists() else 'not-started'
        attempts_path = self.directory/'launch-attempts.json'
        attempts = owned_json(attempts_path) if attempts_path.exists() else {}
        previous = attempts.get(key)
        if previous and previous['state_sha256'] == fingerprint:
            raise ValueError('Controller restart already attempted for this state; inspect its log')
        self._pins(spec)
        self._supervisor_pins()
        if spec.get('declared_followup'):
            if self.trusted_followup(force=True) != spec:
                raise ValueError('Declared followup changed before controller restart')
        if self._manual(Path(spec['directory'])):
            raise ValueError('Manual pause/cancel requires operator action')
        # A dead controller may be restarted while its native allocations keep
        # running. Missing or terminal failed claims require explicit proof or
        # operator review first; raw status="running" is not a permission slip.
        live = self._queue()
        for path in (Path(spec['directory'])/'cases').glob('*.json'):
            case = owned_json(path)
            if (case['status'] != 'verified-complete' and
                    (case['status'] != 'running' or str(case.get('slurm_job_id')) not in live)):
                raise ValueError('A controller restart has an unresolved native attempt')
        ledger = owned_json(Path(spec['directory'])/'dispatch/submissions.json')
        if any(t.get('status') == 'submission-pending' for t in ledger['candidates'].values()):
            raise ValueError('An uncertain scheduler submission blocks controller restart')
        if supervisor:
            settings = self.definition['supervisor']
            argv, module = settings['argv'], settings['module_root']
            if self.process_alive(None, argv[1:]):
                return None
        else:
            module = spec['module_root']
            argv = [spec['python'], '-m', 'cameo_glue_bridge.remote', '--policy',
                str(Path(spec['directory'])/'deployment.json'), 'dispatch', '--campaign', spec['campaign_id']]
            if self.process_alive(None, ['cameo_glue_bridge.remote', spec['campaign_id']]):
                return None
        env = dict(os.environ, PYTHONPATH=module, PYTHONDONTWRITEBYTECODE='1')
        # Persist intent first: a failed fork cannot create a restart storm.
        attempts[key] = dict(state_sha256=fingerprint, attempted_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        atomic_json(attempts_path, attempts)
        receipt = self.launch(argv, env=env, cwd=Path(spec['directory']), log=self.directory/(key+'.log'))
        attempts[key].update(receipt)
        atomic_json(attempts_path, attempts)
        return dict(action='start-controller', controller=key, **receipt)

    def poll(self):
        result = dict(schema='glue-head-supervisor-heartbeat-v1', pid=os.getpid(),
            observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), status='healthy', alerts=[], actions=[])
        try:
            if not self._validated:
                self._supervisor_pins()
                for spec in self.definition['campaigns']:
                    self._pins(spec)
                self._validated = True
            specs = list(self.definition['campaigns'])
            late = self.trusted_followup()
            if late:
                specs.append(late)
            live = None
            ready_supervisor = False
            pipeline_blocked = False
            for spec in specs:
                try:
                    root = Path(spec['directory'])
                    if self._manual(root):
                        pipeline_blocked |= spec['launch_role'] == 'recovery-supervisor'
                        raise ValueError('Manual pause/cancel is retained')
                    path = root/'dispatcher.json'
                    state = owned_json(path) if path.exists() else dict(status='not-started')
                    status = state['status']
                    alive = self.process_alive(state.get('pid'), ['cameo_glue_bridge.remote', spec['campaign_id']])
                    if alive:
                        # In particular attach to an orphaned healthy child; do
                        # not launch a second parent that would compete for it.
                        if status != 'running':
                            raise ValueError('Live controller reports '+status)
                        continue
                    if status == 'requires-review':
                        live = self._queue() if live is None else live
                        result['actions'].append(self._recover(spec, self._loss_plan(spec, live)))
                        status = 'stopped'
                    if status in ('paused', 'cancelled'):
                        raise ValueError('Controller is '+status+'; no automatic restart')
                    if spec['launch_role'] == 'recovery-supervisor':
                        if status in ('complete', 'stopped', 'not-started', 'running'):
                            # A currently active stage takes precedence over a
                            # completed initial cohort when a late child exists.
                            if late is None or spec['campaign_id'] == late['campaign_id']:
                                ready_supervisor = True
                        else:
                            raise ValueError('Unknown recovery controller state: '+status)
                    elif status in ('running', 'stopped', 'not-started'):
                        action = self._start(spec)
                        if action:
                            result['actions'].append(action)
                    elif status != 'complete':
                        raise ValueError('Unknown controller state: '+status)
                except Exception as error:
                    pipeline_blocked |= spec['launch_role'] == 'recovery-supervisor'
                    result['alerts'].append(dict(campaign=spec['name'], error=type(error).__name__+': '+str(error)))
            supervisor = self.definition.get('supervisor')
            if supervisor and ready_supervisor and not pipeline_blocked and not Path(supervisor['completion_path']).exists():
                if not self.process_alive(None, supervisor['argv'][1:]):
                    parent = next(s for s in reversed(specs) if s['launch_role'] == 'recovery-supervisor')
                    action = self._start(parent, supervisor=True)
                    if action:
                        result['actions'].append(action)
        except Exception as error:
            result['alerts'].append(dict(error=type(error).__name__+': '+str(error)))
        if result['alerts']:
            result['status'] = 'requires-attention'
        atomic_json(self.directory/'heartbeat.json', result)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--definition', type=Path, required=True)
    parser.add_argument('--definition-sha256', required=True)
    parser.add_argument('--state-directory', type=Path, required=True)
    parser.add_argument('--once', action='store_true', help='Perform one normal guarded monitoring cycle')
    args = parser.parse_args()
    if sha(args.definition) != args.definition_sha256:
        raise ValueError('Head supervisor definition checksum differs')
    definition = owned_json(args.definition)
    with monitor_lock(args.state_directory):
        supervisor = HeadSupervisor(definition, args.state_directory)
        while True:
            state = supervisor.poll()
            if args.once:
                print(json.dumps(state, indent=2))
                return
            time.sleep(max(10, definition.get('poll_interval_s', 20)))


if __name__ == '__main__':
    main()
