"""Explicit compute variants and scheduler resources; never scientific values."""
from copy import deepcopy
import math
import os
from pathlib import Path

from .contracts import identity, positive_int, safe_name


def validate_resources(resources, policy):
    if resources['partition'] not in policy['partitions']:
        raise ValueError('Partition is outside deployment policy')
    for name, cap in [('max_concurrent_jobs', 'max_concurrent_jobs'), ('cpus_per_task', 'max_cpus_per_task'),
                      ('memory_mb', 'max_memory_mb'), ('time_limit_s', 'max_time_s')]:
        positive_int(resources[name], name, policy[cap])
    gpus = resources.get('gpus_per_task', 1)
    if type(gpus) is not int or gpus not in (0, 1):
        raise ValueError('A task requests zero or one GPU')
    if gpus:
        positive_int(resources['minimum_gpu_memory_mb'], 'minimum_gpu_memory_mb')
        if resources.get('gpu_type') is not None:
            safe_name(resources['gpu_type'], 'GPU resource type')
    if resources.get('nodes'):
        if (not isinstance(resources['nodes'], list) or not resources['nodes'] or
                not set(resources['nodes']) <= set(policy.get('approved_nodes', []))):
            raise ValueError('Unapproved compute node')
    if 'nice' in resources and (type(resources['nice']) is not int or not 0 <= resources['nice'] <= 10000):
        raise ValueError('Pool nice adjustment must be an integer from zero to 10000')
    return resources


def validate_execution(execution, policy):
    if execution.get('strategy') != 'opportunistic-v1':
        raise ValueError('Unsupported automatic execution strategy')
    pools = execution.get('pools')
    if not isinstance(pools, list) or not pools:
        raise ValueError('Automatic execution requires explicit resource pools')
    seen, backends, slots = set(), set(), 0
    for pool in pools:
        if 'admission_gates' in pool:
            from .admission import validate_gates
            validate_gates(pool, policy)
        name = safe_name(pool['id'], 'resource pool ID')
        if name in seen:
            raise ValueError('Duplicate resource pool ID')
        seen.add(name)
        backend = pool['backend']; resources = validate_resources(pool['resources'], policy)
        if 'release' in pool and pool['release'] not in policy['approved_releases']:
            raise ValueError('Pool native release is outside deployment policy')
        if backend not in policy.get('allowed_backends', ['cuda']):
            raise ValueError('Pool backend is outside deployment policy')
        if (backend == 'cuda') != bool(resources.get('gpus_per_task', 1)):
            raise ValueError('Pool backend and GPU reservation differ')
        if not resources.get('nodes'):
            raise ValueError('Automatic pools require explicit approved nodes')
        if len(resources['nodes']) != 1:
            known = policy.get('scheduler_nodes')
            if (not isinstance(known, list) or not known or
                    not set(resources['nodes']) <= set(known)):
                raise ValueError('Alternative-node pools require an explicit reviewed complete scheduler-node inventory')
        positive_int(pool['max_pending_jobs'], 'pending pool window', policy['max_concurrent_jobs'])
        positive_int(pool['max_running_jobs'], 'running pool window', policy['max_concurrent_jobs'])
        if pool['max_running_jobs'] != resources['max_concurrent_jobs']:
            raise ValueError('Pool concurrency and scheduler resource cap differ')
        minimum = pool.get('minimum_unclaimed_jobs', 0)
        if type(minimum) is not int or minimum < 0:
            raise ValueError('Minimum unclaimed jobs must be a nonnegative integer')
        if 'minimum_unclaimed_jobs' in pool and backend != 'cpu':
            raise ValueError('Minimum unclaimed jobs applies only to CPU pools')
        positive_int(pool.get('stage_out_s', 120), 'stage-out allowance', resources['time_limit_s'])
        if 'caps' in pool:
            if not isinstance(pool['caps'], dict) or set(pool['caps']) - {'timeout_s', 'max_output_bytes'}:
                raise ValueError('Pool execution caps contain unsupported values')
            if 'timeout_s' in pool['caps']:
                validate_timeout(pool['caps']['timeout_s'], pool)
            if 'max_output_bytes' in pool['caps']:
                positive_int(pool['caps']['max_output_bytes'], 'pool output size estimate')
        affinity = pool.get('native_affinity')
        if affinity is not None:
            if (not isinstance(affinity, dict) or affinity.get('strategy') != 'physical-core'
                    or set(affinity) - {'strategy', 'threads', 'offset'}):
                raise ValueError('Unsupported native affinity policy')
            positive_int(affinity['threads'], 'native thread count', resources['cpus_per_task'])
            if type(affinity.get('offset', 0)) is not int or affinity.get('offset', 0) < 0:
                raise ValueError('Native affinity offset must be a nonnegative integer')
        slots += pool['max_running_jobs']; backends.add(backend)
        if backend == 'cuda':
            names = pool.get('allowed_gpu_names')
            if (not isinstance(names, list) or not names or
                    not set(names) <= set(policy['allowed_gpu_names'])):
                raise ValueError('Pool GPU names require an explicit approved compatibility set')
    if backends != {'cpu', 'cuda'} or slots > policy['max_concurrent_jobs']:
        raise ValueError('Automatic execution requires bounded CPU and CUDA pools')
    dispatch = execution.get('dispatcher', {})
    for key, default, lower, upper in [('poll_interval_s', 10, 1, 60), ('cpu_grace_s', 3, 0, 60)]:
        value = dispatch.get(key, default)
        if type(value) not in (int, float) or not lower <= value <= upper:
            raise ValueError('Invalid dispatcher timing: ' + key)
    return execution


def validate_timeout(timeout, pool):
    if (type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0
            or timeout > pool['resources']['time_limit_s'] - pool.get('stage_out_s', 120)):
        raise ValueError('Native timeout must leave the pool stage-out allowance')
    return timeout


def effective_caps(template, pool):
    """Resolve transport execution ceilings without changing physical inputs."""
    caps = dict(template['caps'])
    caps.update(pool.get('caps', {}))
    validate_timeout(caps['timeout_s'], pool)
    return caps


def native_cpu_binding(specification, slot, *, allowed=None, topology=Path('/sys/devices/system/cpu')):
    """Select distinct physical cores exclusively inside the allocated mask."""
    if type(slot) is not int or slot < 0:
        raise ValueError('Native affinity requires a nonnegative persisted pool slot')
    if specification.get('strategy') != 'physical-core':
        raise ValueError('Unsupported native affinity strategy')
    permitted = sorted(os.sched_getaffinity(0) if allowed is None else allowed)
    if not permitted:
        raise ValueError('Native affinity requires a nonempty allocated CPU mask')
    representatives = {}
    for cpu in permitted:
        directory = Path(topology)/('cpu'+str(cpu))/'topology'
        # Missing topology is an admission error, rather than silently treating
        # SMT siblings as independent physical cores.
        key = ((directory/'physical_package_id').read_text().strip(),
               (directory/'core_id').read_text().strip())
        representatives.setdefault(key, cpu)
    choices = sorted(representatives.values())
    threads = positive_int(specification['threads'], 'native thread count', len(choices))
    start = (specification.get('offset', 0)+slot) % len(choices)
    selected = [choices[(start+i) % len(choices)] for i in range(threads)]
    return dict(strategy='physical-core', pool_slot=slot, allowed_cpus=permitted,
                physical_core_representatives=choices, selected_cpus=selected,
                native_threads=threads)


def eligible_pools(layout, pools):
    declarations = layout.get('execution_backends', {})
    if 'cpu' not in declarations:
        raise ValueError('Automatic execution requires a declared CPU compute variant')
    eligible = []
    for pool in pools:
        backend = pool['backend']
        if backend not in declarations:
            continue
        if backend == 'cuda':
            declaration = declarations['cuda']
            if (pool['resources']['minimum_gpu_memory_mb'] < declaration['minimum_gpu_memory_mb'] or
                    not set(pool['allowed_gpu_names']) <= set(declaration['allowed_gpu_names'])):
                continue
        eligible.append(pool['id'])
    if not any(pool['backend'] == 'cpu' and pool['id'] in eligible for pool in pools):
        raise ValueError('No admitted CPU fallback exists for this layout')
    return eligible


def resolve_request(template, pool, *, hardware=None):
    if template.get('backend') != 'auto' or pool['id'] not in template['eligible_pools']:
        raise ValueError('Resource pool is not eligible for this immutable case')
    request = deepcopy(template)
    request['backend'] = pool['backend']
    if 'release' in pool:
        request['release'] = deepcopy(pool['release'])
    request['caps'] = effective_caps(template, pool)
    request['execution_selection'] = dict(base_request_identity=identity(template), pool_id=pool['id'],
        resources=deepcopy(pool['resources']), hardware=deepcopy(hardware or {}))
    if pool.get('native_affinity') is not None:
        request['execution_selection']['native_affinity'] = deepcopy(pool['native_affinity'])
    return request


def verify_resolved_request(template, request, pools):
    selection = request.get('execution_selection', {})
    pool = next((p for p in pools if p['id'] == selection.get('pool_id')), None)
    if pool is None or request != resolve_request(template, pool, hardware=selection.get('hardware')):
        raise ValueError('Archived request is not an authorized compute variant of the immutable case')
    return request
