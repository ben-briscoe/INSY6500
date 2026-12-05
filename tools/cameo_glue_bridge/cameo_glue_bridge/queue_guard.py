"""Avoid false GPU backfill reservations without changing job priorities.

When every GPU on a node is allocated to verified running jobs, pending GPU
candidates can wait for EITHER running GPU job to terminate. Slurm releases this
OR dependency itself as soon as a GPU allocation ends. CPU jobs are never
prerequisites, and Nice/Priority, resource limits and native work never change.
If occupancy is uncertain this process does nothing: GPU progress comes first.
"""
import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time

from .contracts import atomic_json, digest, read_json, verify_seal


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def command(argv):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=30,
                            stdin=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError('Queue priority command failed: '+result.stderr.strip()[:1000])
    return result.stdout


class QueueGuard:
    def __init__(self, config, *, run_command=command, uid=None):
        if config.get('schema') != 'glue-gpu-queue-gate-v1':
            raise ValueError('Unsupported GPU queue configuration')
        self.uid = os.getuid() if uid is None else uid
        self.run_command = run_command
        self.interval = config.get('poll_interval_s', 30)
        if type(self.interval) is not int or not 10 <= self.interval <= 300:
            raise ValueError('Queue interval must be 10 to 300 seconds')
        self.capacity = config.get('gpu_capacity_by_node', {})
        if not self.capacity or any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]*', node)
                or type(count) is not int or not 1 <= count <= 16
                for node, count in self.capacity.items()):
            raise ValueError('Expected explicit GPU capacities by node')
        self.directory = self._owned_directory(config['state_directory'], create=True)
        self.campaigns = {}
        if not 1 <= len(config.get('campaigns', [])) <= 64:
            raise ValueError('Expected one to 64 explicit campaigns')
        for entry in config['campaigns']:
            cid = digest(entry['campaign_id'])
            if cid in self.campaigns:
                raise ValueError('Duplicate campaign identity')
            directory = self._owned_directory(entry['directory'])
            campaign = self._read_owned(directory/'campaign.json')
            verify_seal(campaign)
            if campaign['identity'] != cid:
                raise ValueError('Campaign directory identity differs')
            pools = {p['id']: p for p in campaign['execution']['pools']}
            if not any(p['backend'] == 'cpu' for p in pools.values()):
                raise ValueError('Queue priority guard requires a CPU pool')
            for pool in pools.values():
                if pool['backend'] != 'cuda':
                    continue
                resources = pool.get('resources', {})
                nodes = resources.get('nodes', [])
                if (len(nodes) != 1 or nodes[0] not in self.capacity or
                        resources.get('gpus_per_task') != 1 or
                        not re.fullmatch(r'[A-Za-z0-9_.-]+', resources.get('gpu_type', ''))):
                    raise ValueError('GPU gates require one typed GPU on an explicit node')
            self.campaigns[cid] = (directory, pools)
        self.stopping = False
        self.total_gates = 0

    def _owned_directory(self, value, *, create=False):
        path = Path(value)
        if not path.is_absolute() or '..' in path.parts or path.is_symlink():
            raise ValueError('Expected an explicit owned directory')
        if create:
            path.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not path.is_dir() or path.stat().st_uid != self.uid:
            raise ValueError('Queue directory has a different owner')
        return path

    def _read_owned(self, path):
        if path.is_symlink() or path.stat().st_uid != self.uid:
            raise ValueError('Queue record has a different owner')
        return read_json(path)

    def _active(self, cid, directory):
        if any((directory/name).exists() for name in ('pause.json', 'cancel-request.json')):
            return False
        state = self._read_owned(directory/'dispatcher.json')
        if state.get('campaign_id') != cid:
            raise ValueError('Dispatcher identity differs')
        return state.get('status') not in ('complete', 'cancelled', 'paused', 'requires-review')

    def _snapshot(self):
        text = self.run_command(['squeue', '--noheader', '--user='+str(self.uid),
                                 '--format=%i|%T|%j|%k|%U|%N|%b|%E'])
        result = []
        seen = set()
        for line in text.splitlines():
            if not line.strip():
                continue
            fields = [x.strip() for x in line.split('|')]
            if len(fields) != 8 or not fields[4].isdecimal():
                raise ValueError('Unrecognized GPU queue snapshot')
            job, state, name, comment, owner, node, gres, dependency = fields
            # Other user campaigns can be arrays; our candidates are plain jobs.
            if not job.isdecimal():
                continue
            if job in seen:
                raise ValueError('Duplicate scheduler job identity')
            seen.add(job)
            result.append(dict(job=job, state=state, name=name, comment=comment,
                               owner=int(owner), node=node, gres=gres, dependency=dependency))
        return result

    def tick(self, *, dry_run=False):
        active = {cid: item for cid, item in self.campaigns.items()
                  if self._active(cid, item[0])}
        selected = []
        gates = {}
        if active:
            ledgers = {}
            for cid, (directory, _) in active.items():
                ledger = self._read_owned(directory/'dispatch/submissions.json')
                if (ledger.get('campaign_id') != cid or
                        ledger.get('schema') != 'glue-opportunistic-submissions-v1'):
                    raise ValueError('Submission ledger identity differs')
                ledgers[cid] = ledger['candidates']
            verified = []
            for job in self._snapshot():
                if job['owner'] != self.uid:
                    continue
                match = re.fullmatch(r'cg:([0-9a-f]{64}):([0-9a-f]{64})', job['comment'])
                if not match or match[1] not in active:
                    continue
                cid, token = match.groups()
                record = ledgers[cid].get(token, {})
                directory, pools = active[cid]
                pool = pools.get(record.get('pool_id'), {})
                if (pool.get('backend') != 'cuda' or record.get('token') != token or
                        str(record.get('slurm_job_id')) != job['job'] or
                        record.get('exact_job_name') != job['name'] or
                        record.get('comment') != job['comment'] or
                        record.get('status') != 'submitted'):
                    continue
                resources = pool['resources']
                if job['gres'] != 'gres:gpu:'+resources['gpu_type']+':1':
                    continue
                verified.append((cid, job, resources['nodes'][0]))
            for node, capacity in self.capacity.items():
                anchors = sorted([job['job'] for _, job, expected_node in verified
                                  if expected_node == node and job['node'] == node
                                  and job['state'] == 'RUNNING'], key=int)
                # Unknown occupancy, multi-GPU jobs, or a free GPU are reasons
                # to leave candidates immediately eligible, never to hold them.
                if len(anchors) != capacity:
                    continue
                dependency = '?'.join('afterany:'+job for job in anchors)
                jobs = sorted([job['job'] for cid, job, expected_node in verified
                               if expected_node == node and job['state'] == 'PENDING'
                               and job['dependency'] in ('', '(null)')
                               and self._active(cid, active[cid][0])], key=int)
                if not jobs:
                    continue
                gates[node] = dependency
                if not dry_run:
                    # If an anchor finishes after the snapshot, afterany is
                    # already satisfied. It can never wait on CPU work or on
                    # BOTH anchors. Slurm releases it without a helper poll.
                    self.run_command(['scontrol', 'update', 'JobId='+','.join(jobs),
                                      'Dependency='+dependency])
                    self.total_gates += len(jobs)
                selected.extend(jobs)
        selected.sort(key=int)
        result = dict(schema='glue-gpu-queue-gate-status-v1', pid=os.getpid(),
                      status='running' if active else 'complete', updated_utc=now(),
                      active_campaigns=len(active), gates_by_node=gates,
                      gated_job_ids=[] if dry_run else selected,
                      eligible_job_ids=selected, dry_run=dry_run,
                      total_gates=self.total_gates, priority_changes=False)
        atomic_json(self.directory/'status.json', result)
        if selected and not dry_run:
            with (self.directory/'gates.jsonl').open('a', encoding='utf-8') as log:
                os.chmod(log.name, 0o600)
                log.write(json.dumps(result, sort_keys=True)+'\n')
        return result

    def run(self, *, max_iterations=None, dry_run=False):
        with (self.directory/'run.lock').open('a+b') as lock:
            os.chmod(lock.name, 0o600)
            try:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return dict(status='already-running')
            def stop(signum, frame):
                self.stopping = True
            previous = {sig: signal.signal(sig, stop) for sig in (signal.SIGTERM, signal.SIGINT)}
            try:
                count = 0
                while not self.stopping:
                    try:
                        result = self.tick(dry_run=dry_run)
                    except Exception as error:
                        result = dict(status='retrying', pid=os.getpid(), updated_utc=now(),
                                      error=type(error).__name__+': '+str(error)[:1000])
                        atomic_json(self.directory/'status.json', result)
                    count += 1
                    if result['status'] == 'complete' or (max_iterations is not None and count >= max_iterations):
                        return result
                    time.sleep(self.interval)
                result = dict(status='stopped', pid=os.getpid(), updated_utc=now())
                atomic_json(self.directory/'status.json', result)
                return result
            finally:
                for sig, handler in previous.items():
                    signal.signal(sig, handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--once', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if (args.config.is_symlink() or args.config.stat().st_uid != os.getuid() or
            args.config.stat().st_mode & 0o022):
        raise ValueError('Queue configuration must be owned and not writable by other users')
    result = QueueGuard(read_json(args.config)).run(
        max_iterations=1 if args.once or args.dry_run else None, dry_run=args.dry_run)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
