"""Small, explicit transport contracts; no executable expressions in model data."""
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def identity(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def sealed(value):
    result = dict(value)
    result.pop('identity', None)
    result['identity'] = identity(result)
    return result


def digest(value):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
        raise ValueError('Expected a SHA-256 identity')
    return value


def verify_seal(value):
    digest(value.get('identity'))
    if value['identity'] != identity({k: v for k, v in value.items() if k != 'identity'}):
        raise ValueError('Manifest identity differs from its contents')
    return value


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def positive_int(value, name, maximum=None):
    if type(value) is not int or value < 1 or (maximum is not None and value > maximum):
        raise ValueError('Invalid positive integer: ' + name)
    return value


def safe_name(value, name='name'):
    if not isinstance(value, str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,79}', value):
        raise ValueError('Invalid simple ' + name)
    return value


def under_root(path, root):
    p, base = Path(path), Path(root)
    if not p.is_absolute() or not base.is_absolute() or '..' in p.parts or '..' in base.parts:
        raise ValueError('Expected an absolute path without parent traversal')
    if p == base or base not in p.parents:
        raise ValueError('Path lies outside its deployment root: ' + str(p))
    # Resolve existing path segments too: a symlink cannot escape a declared root.
    resolved, resolved_base = p.resolve(), base.resolve()
    if resolved == resolved_base or resolved_base not in resolved.parents:
        raise ValueError('Resolved path lies outside its deployment root')
    return p


def read_json(path, maximum_bytes=128*1024*1024):
    p = Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size > maximum_bytes:
        raise ValueError('Expected a bounded regular JSON file: ' + str(p))
    return json.loads(p.read_text(), parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def atomic_json(path, value, *, immutable=False):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    data = (canonical(value)+'\n').encode()
    if p.is_symlink():
        raise ValueError('Refusing a symlink state file')
    if immutable and p.exists():
        if p.read_bytes() != data:
            raise ValueError('Refusing to replace immutable data: ' + str(p))
        return
    fd, temporary = tempfile.mkstemp(prefix='.'+p.name+'.', dir=p.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, p)
        if os.name == 'posix':
            dfd = os.open(p.parent, os.O_DIRECTORY)
            try: os.fsync(dfd)
            finally: os.close(dfd)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)


@contextmanager
def exclusive_lock(path):
    """Remote Linux catalog lock. A lost client cannot release another owner."""
    import fcntl
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with p.open('a+b') as stream:
        os.chmod(p, 0o600)
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try: yield
        finally: fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def validate_policy(policy):
    verify_seal(policy)
    if policy.get('schema') != 'cameo-glue-deployment-v1':
        raise ValueError('Unsupported deployment policy')
    for name in ('campaign_root', 'request_root', 'scratch_root', 'archive_root', 'worker_path', 'python_executable'):
        p = policy.get(name)
        if not isinstance(p, str) or not Path(p).is_absolute() or '..' in Path(p).parts or '\n' in p or '\r' in p:
            raise ValueError('Invalid deployment path: '+name)
    digest(policy['worker_sha256'])
    for key in ('max_jobs', 'max_array_tasks', 'max_concurrent_jobs', 'max_cpus_per_task', 'max_memory_mb', 'max_time_s', 'max_output_bytes'):
        positive_int(policy[key], key)
    if policy['scratch_root'] == policy['archive_root']:
        raise ValueError('Scratch and durable storage must be distinct')
    if 'allowed_backends' in policy and (not isinstance(policy['allowed_backends'], list)
            or not policy['allowed_backends'] or set(policy['allowed_backends'])-{'cpu','cuda'}):
        raise ValueError('Explicit cpu/cuda backend names are required')
    if 'gpu_scheduler_verified'in policy and not isinstance(policy['gpu_scheduler_verified'],bool):
        raise ValueError('Scheduler readiness must be an explicit Boolean')
    if policy.get('approved_nodes')and any(safe_name(x)!=x for x in policy['approved_nodes']):
        raise ValueError('Invalid approved compute node names')
    if not policy.get('partitions') or any(safe_name(x) != x for x in policy['partitions']):
        raise ValueError('Explicit allowed Slurm partitions required')
    if not policy.get('approved_releases') or not policy.get('approved_python'):
        raise ValueError('Pinned native releases and orchestration source required')
    gpu_names = policy.get('allowed_gpu_names', [])
    needs_gpu = 'cuda' in policy.get('allowed_backends', ['cuda'])
    if (not isinstance(gpu_names, list) or (needs_gpu and not gpu_names)
            or any(not isinstance(x,str) or not x.strip() or '\n' in x for x in gpu_names)):
        raise ValueError('Explicit approved GPU model names required')
    if 'admission_sources' in policy:
        from .admission import validate_sources
        validate_sources(policy)
        if policy['admission_sources'] and 'admission.py' not in policy.get('bridge_sources', {}):
            raise ValueError('Admission gates require a pinned bridge implementation')
    return policy


def validate_campaign(campaign, policy):
    validate_policy(policy); verify_seal(campaign)
    if campaign.get('schema') == 'cameo-glue-layout-campaign-v1':
        from .layout_campaign import validate_layout_campaign
        return validate_layout_campaign(campaign, policy)
    if campaign.get('schema') != 'cameo-glue-campaign-v1' or campaign.get('deployment_id') != policy['identity']:
        raise ValueError('Campaign belongs to a different deployment')
    model = campaign['model']
    digest(model['source_sha256'])
    if not isinstance(model.get('element'), str) or not model['element'].strip():
        raise ValueError('Model source element required')
    resources = campaign['resources']
    if resources.get('partition') not in policy['partitions']:
        raise ValueError('Slurm partition is not allowed by this deployment')
    for name, cap in [('max_concurrent_jobs','max_concurrent_jobs'), ('cpus_per_task','max_cpus_per_task'),
                      ('memory_mb','max_memory_mb'), ('time_limit_s','max_time_s')]:
        positive_int(resources[name], name, policy[cap])
    positive_int(resources['minimum_gpu_memory_mb'], 'minimum_gpu_memory_mb')
    if resources.get('gpu_type') is not None: safe_name(resources['gpu_type'], 'GPU resource type')
    if resources.get('nodes'):
        if not isinstance(resources['nodes'],list)or not set(resources['nodes'])<=set(policy.get('approved_nodes',[])):
            raise ValueError('Campaign requests an unapproved compute node')
    jobs = campaign['jobs']
    if not isinstance(jobs, list) or not jobs or len(jobs) > policy['max_jobs']:
        raise ValueError('Invalid campaign job count')
    identifiers = set(); request_ids = set(); run_ids = set()
    for job in jobs:
        logical = digest(job['logical_id'])
        if logical in identifiers: raise ValueError('Duplicate logical native case')
        identifiers.add(logical)
        if job['mode'] not in ('none','scao','mcao','single','two','singleDM1','singleDM2'):
            raise ValueError('Unknown correction mode')
        request = job['request']
        if request.get('schema') != 'mcao-native-worker-request-v1' or request.get('backend') != 'cuda':
            raise ValueError('Expected a native CUDA worker transport request')
        safe_name(request['run_id'], 'run ID')
        if request['run_id'] in run_ids or job['request_sha256'] in request_ids:
            raise ValueError('Distinct native cases require distinct run IDs and transport requests')
        run_ids.add(request['run_id']); request_ids.add(job['request_sha256'])
        if request['worker_sha256'] != policy['worker_sha256'] or request['cuda_visible_devices'] != 'slurm':
            raise ValueError('Worker identity or scheduler GPU binding differs')
        if request['release'] not in policy['approved_releases'] or request['python'] not in policy['approved_python']:
            raise ValueError('Native/software closure is not approved for this deployment')
        if request['scratch_root'] != policy['scratch_root'] or request['archive_root'] != policy['archive_root']:
            raise ValueError('Worker scratch/archive roots differ from deployment policy')
        if request.get('cleanup_verified_success') is not True:
            raise ValueError('Verified archive cleanup policy is required')
        caps = request['caps']; timeout = caps['timeout_s']
        if isinstance(timeout, bool) or not isinstance(timeout,(int,float)) or not math.isfinite(timeout) or not 0 < timeout <= resources['time_limit_s']-120:
            raise ValueError('Native timeout must leave at least 120 seconds for verified stage-out')
        positive_int(caps['max_output_bytes'], 'native output size estimate')
        under_root(request['xml']['path'], policy['request_root']); digest(request['xml']['sha256'])
        for item in request.get('inputs', []):
            safe_name(item['name'], 'supporting filename')
            under_root(item['path'], policy['request_root']); digest(item['sha256'])
        if job['request_sha256'] != identity(request):
            raise ValueError('Transport template identity differs')
    return campaign


def budget_preview(trials, modes, seconds_per_case, slots):
    positive_int(trials, 'physical trials'); positive_int(modes, 'correction modes'); positive_int(slots, 'parallel GPU slots')
    if not math.isfinite(seconds_per_case) or seconds_per_case <= 0: raise ValueError('Positive measured case estimate required')
    cases = trials*modes
    return dict(physical_trials=trials, correction_modes=modes, native_mode_cases=cases,
                serial_hours=cases*seconds_per_case/3600,
                ideal_parallel_hours=cases*seconds_per_case/(3600*slots), parallel_gpu_slots=slots,
                qualification='Planning lower bound; excludes queuing, calibration, stage-out and failed work.')
