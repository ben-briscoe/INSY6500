"""Prepare common layout assets and one explicit sampled-row table, never XML per case."""
from copy import deepcopy
import hashlib
from pathlib import Path
import os

from .contracts import (atomic_json, canonical, digest, identity, positive_int,
                        read_json, safe_name, sealed, sha, under_root, validate_policy)
from .layout import load_layout, package_file
from .layout_sampling import sample_study
from .execution import effective_caps, eligible_pools, validate_execution, validate_resources, validate_timeout


def validate_layout_campaign(campaign, policy):
    """Generic data/runtime admission; layout labels have no execution semantics."""
    from .staging import relative_name
    if campaign['deployment_id'] != policy['identity']:
        raise ValueError('Campaign belongs to another deployment')
    source_closure = policy.get('bridge_sources', {})
    required = {'__init__.py', 'contracts.py', 'remote.py', 'staging.py', 'layout.py',
                'layout_sampling.py', 'layout_campaign.py', 'layout_worker.py', 'native_runner.py'}
    if campaign.get('execution'):
        required |= {'execution.py', 'dispatcher.py', 'cuda_device.py'}
    if not required <= source_closure.keys():
        raise ValueError('Generic campaigns require the complete pinned bridge source closure')
    for name, checksum in source_closure.items():
        if Path(name).name != name or not name.endswith('.py'):
            raise ValueError('Invalid bridge source filename')
        digest(checksum)
    if campaign.get('bridge_identity') != identity(source_closure):
        raise ValueError('Campaign bridge closure identity differs')
    digest(campaign['model']['source_sha256'])
    if not isinstance(campaign['model'].get('element'), str) or not campaign['model']['element'].strip():
        raise ValueError('An explicit model element is required')
    resources = validate_resources(campaign['resources'], policy)
    execution = campaign.get('execution')
    if execution:
        validate_execution(execution, policy)
    gpus = resources.get('gpus_per_task', 1)
    bundle = campaign['input_bundle']
    under_root(bundle['path'], policy['request_root']); digest(bundle['identity']); digest(bundle['manifest_sha256'])
    jobs = campaign['jobs']
    if not isinstance(jobs, list) or not jobs or len(jobs) > policy['max_jobs']:
        raise ValueError('Invalid generic campaign case count')
    cases, requests, run_ids = set(), set(), set()
    for job in jobs:
        digest(job['logical_id']); safe_name(job['layout_id'], 'layout ID')
        request = job['request']
        if request.get('schema') != 'glue-layout-worker-request-v1' or request['bundle'] != bundle:
            raise ValueError('Expected a shared-package generic worker request')
        if request.get('bridge_identity') != campaign['bridge_identity']:
            raise ValueError('Worker request bridge closure differs')
        if execution:
            if request['backend'] != 'auto' or request.get('eligible_pools') != eligible_pools(request, execution['pools']):
                raise ValueError('Automatic request needs its exact eligible compute variants')
        elif request['backend'] not in policy.get('allowed_backends', ['cuda']):
            raise ValueError('Backend is not admitted by deployment policy')
        if not execution and (request['backend'] == 'cuda') != bool(gpus):
            raise ValueError('Worker backend and allocated GPU count differ')
        if request['worker_sha256'] != policy['worker_sha256']:
            raise ValueError('Generic worker identity differs')
        if request['release'] not in policy['approved_releases'] or request['python'] not in policy['approved_python']:
            raise ValueError('Native software closure is not approved')
        if request['scratch_root'] != policy['scratch_root'] or request['archive_root'] != policy['archive_root']:
            raise ValueError('Scratch/archive roots differ from policy')
        if request.get('cleanup_verified_success') is not True:
            raise ValueError('Verified successful stage-out must precede cleanup')
        pools = [p for p in execution['pools'] if p['id'] in request['eligible_pools']] if execution else [dict(resources=resources)]
        for pool in pools:
            caps = effective_caps(request, pool)
            validate_timeout(caps['timeout_s'], pool)
            positive_int(caps['max_output_bytes'], 'output size estimate')
        relative_name(request['layout']['path']); digest(request['layout']['sha256'])
        row = request['row']; relative_name(row['path']); digest(row['sha256'])
        positive_int(row['bytes'], 'row byte count', 8*1024**2)
        if type(row['offset']) is not int or row['offset'] < 0:
            raise ValueError('Invalid central row offset')
        safe_name(request['run_id'], 'run ID')
        if job['request_sha256'] != identity(request):
            raise ValueError('Generic request identity differs')
        if job['logical_id'] in cases or job['request_sha256'] in requests or request['run_id'] in run_ids:
            raise ValueError('Duplicate generic native case')
        cases.add(job['logical_id']); requests.add(job['request_sha256']); run_ids.add(request['run_id'])
    return campaign


def prepare(study_path, profile, output):
    if 'bridge_source_root' in profile:
        from .worker_sources import run_pinned
        return run_pinned(profile,'prepare',study=str(Path(study_path).resolve()),output=str(Path(output).resolve()))
    from .contracts import validate_campaign
    policy = validate_policy(profile['deployment'])
    runtime = profile['layout_runtime']
    execution = None
    if runtime['backend'] == 'auto':
        execution = dict(strategy='opportunistic-v1', pools=deepcopy(runtime['pools']),
                         dispatcher=deepcopy(runtime.get('dispatcher', {})))
        validate_execution(execution, policy)
    plan = sample_study(study_path, maximum_cases=policy['max_jobs'], local_preparers=profile.get('local_preparers'))
    output = Path(output)
    inputs = output / 'inputs'
    inputs.mkdir(parents=True, exist_ok=True, mode=0o700)

    def write(name, wire):
        path = inputs / name
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if path.exists():
            if path.is_symlink() or path.read_bytes() != wire:
                raise ValueError('Prepared immutable input differs: ' + name)
        else:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(wire)
        return path

    def blob(path):
        suffix = path.suffix if len(path.suffix) <= 12 else ''
        name = 'blobs/' + sha(path) + suffix
        write(name, path.read_bytes())
        return name

    manifests, layouts = {}, {}
    for record in plan['layouts']:
        original = Path(record['path'])
        layout = deepcopy(load_layout(original))
        layout['source_manifest_sha256'] = sha(original)
        layout['template']['path'] = blob(package_file(original.parent, layout['template']['path']))
        for asset in layout.get('assets', []):
            asset['path'] = blob(package_file(original.parent, asset['path']))
        if layout.get('parameter_preparation'):
            configuration = layout['parameter_preparation']['configuration']
            configuration['path'] = blob(package_file(original.parent, configuration['path']))
        name = 'layout-' + layout['layout_id'] + '.json'
        wire = (canonical(layout) + '\n').encode()
        write(name, wire)
        manifests[layout['layout_id']] = dict(path=name, sha256=hashlib.sha256(wire).hexdigest())
        layouts[layout['layout_id']] = layout
    definition = read_json(study_path)
    write('study.json', Path(study_path).read_bytes())
    write('model.sysml', package_file(Path(study_path).parent, definition['model']['path']).read_bytes())
    attachments = []
    for artifact in definition.get('artifacts', []):
        file = package_file(Path(study_path).parent, artifact['path'])
        if sha(file) != artifact['sha256']:
            raise ValueError('Study provenance artifact differs')
        attachments.append(dict(source_path=artifact['path'], path=blob(file), sha256=artifact['sha256']))
    write('study-artifacts.json', (canonical(attachments)+'\n').encode())
    bridge_sources = policy.get('bridge_sources', {})
    source_root = Path(__file__).parent
    for name, checksum in bridge_sources.items():
        file = source_root/name
        if Path(name).name != name or file.is_symlink() or not file.is_file():
            raise ValueError('Local bridge source differs from the deployed closure')
        wire = file.read_bytes()
        if hashlib.sha256(wire).hexdigest() != checksum:
            raise ValueError('Local bridge source differs from the deployed closure')
        write('bridge-source/'+name, wire)
    write('bridge-source-closure.json', (canonical(bridge_sources)+'\n').encode())
    summary = {k: v for k, v in plan.items() if k not in ('rows', 'layouts')}
    write('sampling-plan.json', (canonical(summary) + '\n').encode())
    descriptors, lines, offset, case_ids = [], [], 0, set()
    for original in plan['rows']:
        row = deepcopy(original)
        layout = manifests[row['layout_id']]
        row['source_layout_sha256'] = row['layout_sha256']
        row['layout_sha256'] = layout['sha256']
        if row['case_id'] in case_ids:
            raise ValueError('Sampling repeats an identical case; use explicit independent replicates')
        case_ids.add(row['case_id'])
        wire = (canonical(row) + '\n').encode()
        descriptors.append(dict(row_index=len(lines), logical_id=row['case_id'], layout_id=row['layout_id'],
            layout=layout, row=dict(path='rows.jsonl', offset=offset, bytes=len(wire), sha256=hashlib.sha256(wire).hexdigest())))
        lines.append(wire); offset += len(wire)
    write('rows.jsonl', b''.join(lines))
    files = {p.relative_to(inputs).as_posix(): dict(bytes=p.stat().st_size, sha256=sha(p))
             for p in sorted(inputs.rglob('*')) if p.is_file() and p.name != 'bundle-manifest.json'}
    if sum(v['bytes'] for v in files.values()) > policy.get('max_input_bundle_bytes', 2*1024**3):
        raise ValueError('Common layout package exceeds the staging byte budget')
    bundle = sealed(dict(schema='cameo-glue-input-bundle-v1', model=plan['model'], files=files))
    atomic_json(inputs / 'bundle-manifest.json', bundle, immutable=True)
    staged = dict(identity=bundle['identity'], manifest_sha256=sha(inputs/'bundle-manifest.json'),
                  path=str(Path(policy['request_root'])/bundle['identity']))
    jobs = []
    for item in descriptors:
        request = dict(schema='glue-layout-worker-request-v1', run_id='gl-'+item['logical_id'][:40],
            worker_sha256=policy['worker_sha256'], bundle=staged, layout=item['layout'], row=item['row'],
            bridge_identity=identity(bridge_sources),
            backend=runtime['backend'], release=runtime['release'], python=runtime['python'],
            caps=runtime['caps'], scratch_root=policy['scratch_root'], archive_root=policy['archive_root'],
            cleanup_verified_success=True)
        if execution:
            request['execution_backends'] = deepcopy(layouts[item['layout_id']].get('execution_backends', {}))
            request['eligible_pools'] = eligible_pools(request, execution['pools'])
        jobs.append(dict(logical_id=item['logical_id'], layout_id=item['layout_id'], row_index=item['row_index'],
                         request=request, request_sha256=identity(request)))
    content = dict(schema='cameo-glue-layout-campaign-v1', deployment_id=policy['identity'],
        model=plan['model'], input_bundle=staged, sampling_design_id=identity(summary),
        bridge_identity=identity(bridge_sources),
        resources=runtime.get('resources', execution['pools'][0]['resources'] if execution else None), jobs=jobs)
    if execution:
        content['execution'] = execution
    campaign = sealed(content)
    validate_campaign(campaign, policy)
    atomic_json(output/'campaign.json', campaign, immutable=True)
    return dict(campaign=campaign, input_directory=str(inputs), bundle_manifest=bundle,
                physical_trials=plan['physical_scenarios'], native_mode_cases=len(jobs),
                native_invocations=0, submission_status='prepared-not-submitted')
