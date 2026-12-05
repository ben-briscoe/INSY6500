"""Read-only, policy-pinned campaign prerequisites for resource acquisition."""
import os
from pathlib import Path
import stat

from .contracts import digest, positive_int, read_json, safe_name, sha, verify_seal


def validate_sources(policy):
    sources = policy.get('admission_sources', {})
    if not isinstance(sources, dict) or len(sources) > 32:
        raise ValueError('Admission sources must be an explicit bounded allowlist')
    for name, source in sources.items():
        safe_name(name, 'admission source')
        if not isinstance(source, dict) or set(source) != {
                'directory', 'campaign_id', 'campaign_sha256', 'deployment_sha256', 'case_count'}:
            raise ValueError('Admission source requires exact campaign/deployment pins')
        for key in ('campaign_id', 'campaign_sha256', 'deployment_sha256'):
            digest(source[key])
        path = source['directory']
        if (not isinstance(path, str) or not Path(path).is_absolute() or '..' in Path(path).parts
                or '\n' in path or '\r' in path or Path(path).name != source['campaign_id']):
            raise ValueError('Admission source needs its exact absolute campaign directory')
        positive_int(source['case_count'], 'admission source case count', 1000000)
    return sources


def validate_gates(pool, policy):
    gates = pool.get('admission_gates', [])
    if not isinstance(gates, list) or len(gates) > 8:
        raise ValueError('Admission gates must be a bounded conjunction')
    sources = validate_sources(policy)
    for gate in gates:
        if not isinstance(gate, dict) or gate.get('source') not in sources:
            raise ValueError('Admission gate source is outside the policy allowlist')
        state = gate.get('state')
        keys = {'source', 'state'}
        if state == 'case-terminal':
            keys |= {'case_index', 'logical_id'}
            index = gate.get('case_index')
            if type(index) is not int or not 0 <= index < sources[gate['source']]['case_count']:
                raise ValueError('Admission case index lies outside its pinned campaign')
            digest(gate.get('logical_id'))
        elif state not in ('complete', 'not-complete'):
            raise ValueError('Unsupported admission state')
        if set(gate) != keys:
            raise ValueError('Unexpected admission gate fields')
    return gates


def stamp(path):
    if path.is_symlink():
        raise ValueError('Admission evidence cannot be a symlink')
    value = path.stat()
    if value.st_uid != os.getuid():
        raise ValueError('Admission evidence belongs to another user')
    return (value.st_dev, value.st_ino, value.st_mode, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns)


class AdmissionGates:
    """Cache immutable input checks and completed proofs, never active outcomes."""
    def __init__(self, policy):
        self.sources = validate_sources(policy)
        self._pinned = {}
        self._complete = {}

    def _checked(self, path, checksum):
        signature = stamp(path)
        if not stat.S_ISREG(signature[2]):
            raise ValueError('Admission evidence must be a regular file')
        old = self._pinned.get(path)
        if old is not None and old[0] == signature:
            return old[1]
        value = verify_seal(read_json(path))
        if sha(path) != checksum or stamp(path) != signature:
            raise ValueError('Pinned admission evidence changed: '+str(path))
        self._pinned[path] = (signature, value)
        return value

    def _source(self, name):
        spec = self.sources[name]; directory = Path(spec['directory'])
        if not stat.S_ISDIR(stamp(directory)[2]):
            raise ValueError('Admission campaign directory is not a directory')
        campaign = self._checked(directory/'campaign.json', spec['campaign_sha256'])
        policy = self._checked(directory/'deployment.json', spec['deployment_sha256'])
        if (campaign['identity'] != spec['campaign_id'] or campaign['deployment_id'] != policy['identity']
                or len(campaign['jobs']) != spec['case_count']):
            raise ValueError('Admission source identity or case count differs')
        return directory, campaign

    @staticmethod
    def _case(directory, campaign, index):
        path = directory/'cases'/(str(index)+'.json')
        if not path.exists():
            return None
        stamp(path); value = read_json(path)
        if (value.get('index') != index
                or value.get('logical_id') != campaign['jobs'][index]['logical_id']):
            raise ValueError('Admission source case identity differs')
        return value

    def _completed(self, name, directory, campaign):
        state_path = directory/'dispatcher.json'; signature = stamp(state_path)
        state = read_json(state_path)
        if state.get('campaign_id') != campaign['identity']:
            raise ValueError('Admission dispatcher belongs to another campaign')
        if state.get('status') not in ('running', 'complete', 'paused', 'cancelled', 'stopped', 'requires-review'):
            raise ValueError('Admission dispatcher has an unknown state')
        if (directory/'pause.json').exists() or (directory/'cancel-request.json').exists():
            return False
        if state.get('status') != 'complete':
            return False
        cases = directory/'cases'; proof = (signature, stamp(cases))
        if self._complete.get(name) == proof:
            return True
        paths = list(cases.glob('*.json'))
        if len(paths) != len(campaign['jobs']):
            raise ValueError('Completed admission source has missing or extra cases')
        for index in range(len(campaign['jobs'])):
            value = self._case(directory, campaign, index)
            if value is None or value.get('status') != 'verified-complete':
                raise ValueError('Completed admission source has an unverified case')
        if stamp(state_path) != signature or stamp(cases) != proof[1]:
            raise ValueError('Admission completion evidence changed during verification')
        # Verified terminal records are immutable, as in the dispatcher cache.
        self._complete[name] = proof
        return True

    def allows(self, gates):
        for gate in gates:
            name = gate['source']; directory, campaign = self._source(name)
            if gate['state'] == 'case-terminal':
                index = gate['case_index']
                if campaign['jobs'][index]['logical_id'] != gate['logical_id']:
                    raise ValueError('Admission gate names another scientific case')
                value = self._case(directory, campaign, index)
                if value is None or value.get('status') not in ('verified-complete', 'failed'):
                    return False
            else:
                complete = self._completed(name, directory, campaign)
                if complete != (gate['state'] == 'complete'):
                    return False
        return True
