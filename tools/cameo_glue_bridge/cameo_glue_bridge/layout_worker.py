"""Allocated generic layout execution and verified archive transfer; no optical physics."""
from dataclasses import asdict
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import sys
import uuid

from .contracts import atomic_json, digest, exclusive_lock, identity, read_json, sealed, sha, under_root, verify_seal
from .layout import (materialize, package_file, parse_xml, verify_execution_backend,
                     verify_named_seeds, verify_parameter_overrides, verify_asset_bindings)
from .staging import relative_name, verify_staged


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def verify_file(path, checksum):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or sha(path) != digest(checksum):
        raise ValueError('Missing or changed immutable file: ' + str(path))


def runtime(description, python_description):
    root = Path(description['path']).resolve(strict=True)
    manifest = root/'native-bundle.json'
    verify_file(manifest, description['manifest_sha256'])
    verify_file(root/'SHA256SUMS', description['checksums_sha256'])
    data = read_json(manifest)
    if data['closure_identity'] != description['closure_identity']:
        raise ValueError('Native release identity differs')
    expected = {v['destination']: v['sha256'] for v in data['files']}
    expected['bin/gluecli'] = data['launcher_sha256']
    listed = {}
    for line in (root/'SHA256SUMS').read_text().splitlines():
        value, separator, name = line.partition('  ')
        if not separator or name in listed:
            raise ValueError('Malformed native release checksums')
        listed[name] = value
    if listed != expected:
        raise ValueError('Native release checksum inventory differs')
    artifacts = []
    for name, checksum in expected.items():
        file = root/relative_name(name)
        verify_file(file, checksum); artifacts.append(file)
    python_root = Path(python_description['path']).resolve(strict=True)
    verify_file(python_root/'manifest.json', python_description['manifest_sha256'])
    for name, record in read_json(python_root/'manifest.json')['files'].items():
        file = python_root/relative_name(name)
        verify_file(file, record['sha256'])
        if file.stat().st_size != record['bytes']:
            raise ValueError('Python source size differs')
    artifacts += [manifest, root/'SHA256SUMS', python_root/'manifest.json']
    return root, python_root, artifacts


def inventory(directory):
    result = {}
    for path in sorted(Path(directory).rglob('*')):
        if path.is_symlink():
            raise ValueError('Archives cannot contain output symlinks')
        if path.is_file():
            result[path.relative_to(directory).as_posix()] = dict(bytes=path.stat().st_size, sha256=sha(path))
        elif not path.is_dir():
            raise ValueError('Unsupported process output')
    return result


def verify_archive(directory, request_identity, *, common_verifications=None):
    """Verify each case independently; optionally reuse its shared input proof.

    Batch readers may pass one fresh dictionary for a single read operation.
    Its keys bind the resolved common path, expected manifest hash and bundle
    identity. Never retain it between operations: later reads must detect
    changed common assets as well as changed case payloads.
    """
    directory = Path(directory)
    receipt = verify_seal(read_json(directory/'receipt.json'))
    if receipt['request_identity'] != request_identity:
        raise ValueError('Archive belongs to another request')
    actual = inventory(directory)
    actual.pop('receipt.json')
    if actual != receipt['files']:
        raise ValueError('Archive file inventory differs')
    common = Path(receipt['common_archive'])
    key = (str(common.resolve()), receipt['bundle_manifest_sha256'], receipt['bundle_identity'])
    if common_verifications is not None and key in common_verifications:
        return receipt
    verify_file(common/'bundle-manifest.json', receipt['bundle_manifest_sha256'])
    manifest = verify_seal(read_json(common/'bundle-manifest.json'))
    if manifest['identity'] != receipt['bundle_identity']:
        raise ValueError('Archived common package identity differs')
    for name, description in manifest['files'].items():
        verify_file(common/relative_name(name), description['sha256'])
    if common_verifications is not None:
        common_verifications[key] = manifest
    return receipt


def common_archive(policy, bundle):
    manifest = verify_staged(policy, bundle)
    destination = Path(policy['archive_root'])/'common'/bundle['identity']
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with exclusive_lock(destination.parent/('.'+bundle['identity']+'.lock')):
        if not destination.exists():
            temporary = destination.with_name('.'+destination.name+'.'+uuid.uuid4().hex)
            temporary.mkdir(mode=0o700)
            for name, record in manifest['files'].items():
                target = temporary/relative_name(name)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(Path(bundle['path'])/name, target)
                verify_file(target, record['sha256'])
            shutil.copyfile(Path(bundle['path'])/'bundle-manifest.json', temporary/'bundle-manifest.json')
            temporary.rename(destination)
        verify_file(destination/'bundle-manifest.json', bundle['manifest_sha256'])
        for name, record in manifest['files'].items():
            verify_file(destination/relative_name(name), record['sha256'])
    return destination


def run(request, policy, *, runner_factory=None):
    """One row in one allocated task. Never retries an uncertain native attempt."""
    request_id = identity(request)
    bridge_sources = policy.get('bridge_sources', {})
    if not bridge_sources or request.get('bridge_identity') != identity(bridge_sources):
        raise ValueError('Generic bridge source closure is missing or differs')
    for name, checksum in bridge_sources.items():
        if Path(name).name != name or not name.endswith('.py'):
            raise ValueError('Invalid pinned bridge module')
        verify_file(Path(__file__).parent/name, checksum)
    run_name = request['run_id']+'-'+request_id[:16]
    scratch_root = Path(request['scratch_root']).resolve(strict=True)
    archive_root = Path(request['archive_root']).resolve(strict=True)
    work = under_root(scratch_root/run_name, scratch_root)
    archive = under_root(archive_root/run_name, archive_root)
    if archive.exists():
        receipt = verify_archive(archive, request_id)
        return dict(archive=str(archive), receipt=receipt)
    if work.exists():
        raise ValueError('Unarchived scratch attempt exists; explicit recovery is required')
    previous_visibility = os.environ.get('CUDA_VISIBLE_DEVICES')
    effective_visibility = '' if request['backend'] == 'cpu' else previous_visibility
    if request['backend'] == 'cuda' and not effective_visibility:
        raise ValueError('CUDA execution requires an explicit visible-device allocation or development mask')
    # Legacy request field: a planning estimate, never an execution limit.
    output_estimate = request['caps']['max_output_bytes']
    free_space_reserve = 16*1024**2
    if any(shutil.disk_usage(root).free < free_space_reserve for root in [scratch_root, archive_root]):
        raise ValueError('Insufficient actual scratch/archive free space')
    common = common_archive(policy, request['bundle'])
    row_record = request['row']
    with package_file(common, row_record['path']).open('rb') as stream:
        stream.seek(row_record['offset']); wire = stream.read(row_record['bytes'])
    if hashlib.sha256(wire).hexdigest() != row_record['sha256']:
        raise ValueError('Sampled row changed')
    row = json.loads(wire)
    layout_path = package_file(common, request['layout']['path'])
    verify_file(layout_path, request['layout']['sha256'])
    layout = read_json(layout_path)
    if 'execution_backends' in request and request['execution_backends'] != layout.get('execution_backends'):
        raise ValueError('Requested compute variants differ from the immutable layout')
    configuration, input_xml = materialize(layout_path, row, backend=request['backend'])
    selection = request.get('execution_selection') or {}
    affinity_specification = selection.get('native_affinity')
    binding = None
    previous_affinity = None
    if affinity_specification is not None:
        from .execution import native_cpu_binding
        previous_affinity = os.sched_getaffinity(0)
        binding = native_cpu_binding(affinity_specification, selection.get('hardware', {}).get('pool_slot'),
                                     allowed=previous_affinity)
    release, python_root, artifacts = runtime(request['release'], request['python'])
    if 'execution_backends' in request:
        frozen_files = {record['destination'] for record in read_json(release/'native-bundle.json')['files']}
        for library in layout['execution_backends'][request['backend']].get('libraries', []):
            if not ({'models/lib'+library+'.so', 'models/'+library+'.so'} & frozen_files):
                raise ValueError('Execution plugin is outside the frozen native release: ' + library)
    if runner_factory is None:
        # The runner is part of the verified generic bridge closure. Project
        # Python payloads remain optional data/dependency provenance, never an
        # implicit source of simulator or domain-specific worker behavior.
        if 'native_runner.py' not in bridge_sources:
            raise ValueError('Pinned generic native runner is missing')
        from .native_runner import GlueRunner
        runner_factory = GlueRunner
    work.mkdir(mode=0o700)
    marker = dict(uid=os.getuid(), request_identity=request_id, scratch=str(work))
    atomic_json(work/'owner.json', marker)
    (work/'input').mkdir()
    (work/'input/realized.xml').write_bytes(input_xml)
    atomic_json(work/'sample-row.json', row, immutable=True)
    atomic_json(work/'request.json', request, immutable=True)
    atomic_json(work/'deployment.json', policy, immutable=True)
    provenance = dict(request_identity=request_id, release=request['release'], python=request['python'],
                      common_archive=str(common), bundle=request['bundle'], row=row_record,
                      backend=request['backend'], seed_version='semantic-layout-seeds-v1',
                      native_seed_mapping_version=row.get('native_seed_mapping_version', 'unmapped-uint64-v1'),
                      semantic_seed_values=row.get('semantic_seed_values', row['seed_values']),
                      native_seed_values=row['seed_values'],
                      execution_selection=request.get('execution_selection'),
                      effective_cuda_visible_devices=effective_visibility,
                      native_cpu_binding=binding,
                      bridge_identity=request['bridge_identity'], bridge_sources=bridge_sources,
                      hardware=dict(hostname=platform.node(), machine=platform.machine(), python=sys.version,
                          scheduler={key:os.environ[key] for key in ['SLURM_JOB_ID','SLURM_ARRAY_TASK_ID',
                              'SLURM_CPUS_PER_TASK','SLURM_JOB_GPUS','CUDA_VISIBLE_DEVICES'] if key in os.environ}),
                      layout_qualification=layout.get('qualification', dict(status='unspecified')))
    atomic_json(work/'provenance.json', provenance)

    def interrupt(signum, frame):
        raise KeyboardInterrupt('Worker interrupted')

    previous = {sig: signal.signal(sig, interrupt) for sig in [signal.SIGTERM, signal.SIGHUP]}
    outcome = dict(execution_status='worker-error', started_utc=now(), request_identity=request_id)
    thread_variables = ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS')
    previous_threads = {name: os.environ.get(name) for name in thread_variables}
    try:
        os.environ['CUDA_VISIBLE_DEVICES'] = effective_visibility
        if binding is not None:
            os.sched_setaffinity(0, set(binding['selected_cpus']))
            for name in thread_variables:
                os.environ[name] = str(binding['native_threads'])
        runner = runner_factory(release/'bin/gluecli', release/'models', provenance=provenance,
                               timeout_s=request['caps']['timeout_s'], runtime_artifacts=artifacts)
        result = runner.run(configuration, work/'output', replay_key=request_id, allow_retry=False)
        outcome.update(execution_status=result.execution_status, runner_result=asdict(result))
        final = [p for p in Path(result.directory).glob(layout['final_configuration']['glob'])
                 if p.is_file() and p.name not in ('bench.xml', 'realized.xml')]
        if result.execution_status == 'complete':
            if len(final) != 1:
                raise ValueError('Exactly one Glue-produced final output configuration XML is required')
            final_xml = parse_xml(final[0].read_bytes())
            if 'execution_backends' in request:
                verify_execution_backend(layout, final_xml, request['backend'])
            verify_named_seeds(layout, final_xml, row)
            verify_parameter_overrides(layout, final_xml, row)
            verify_asset_bindings(layout, final_xml, layout_path)
            outcome['final_configuration'] = dict(path=final[0].relative_to(work).as_posix(), sha256=sha(final[0]))
    except BaseException as error:
        outcome.update(execution_status='interrupted' if isinstance(error, KeyboardInterrupt) else 'worker-error',
                       error=type(error).__name__+': '+str(error)[:1500])
    finally:
        for sig, handler in previous.items(): signal.signal(sig, handler)
        if previous_affinity is not None:
            os.sched_setaffinity(0, previous_affinity)
            for name, value in previous_threads.items():
                if value is None: os.environ.pop(name, None)
                else: os.environ[name] = value
        if previous_visibility is None:
            os.environ.pop('CUDA_VISIBLE_DEVICES', None)
        else:
            os.environ['CUDA_VISIBLE_DEVICES'] = previous_visibility
    outcome['finished_utc'] = now()
    # A second SIGTERM from a user's cancellation must not interrupt the short
    # verified stage-out after the owned native process has already stopped.
    # The scheduler's hard deadline remains the final bound.
    archive_signals = {sig: signal.signal(sig, signal.SIG_IGN) for sig in (signal.SIGTERM, signal.SIGHUP)}
    try:
        runtime(request['release'], request['python'])
        atomic_json(work/'outcome.json', outcome)
        files = inventory(work)
        payload_bytes = sum(v['bytes'] for v in files.values())
        if shutil.disk_usage(archive_root).free < payload_bytes+free_space_reserve:
            raise OSError('Insufficient archive space for actual output; scratch retained')
        temporary = archive_root/('.'+run_name+'.'+uuid.uuid4().hex)
        shutil.copytree(work, temporary)
        if inventory(temporary) != files or inventory(work) != files:
            raise ValueError('Stage-out verification failed; scratch retained')
        receipt = sealed(dict(schema='glue-layout-run-receipt-v1', request_identity=request_id,
                              execution_status=outcome['execution_status'], files=files,
                              output_size_estimate_bytes=output_estimate, archived_payload_bytes=payload_bytes,
                              common_archive=str(common), bundle_identity=request['bundle']['identity'],
                              bundle_manifest_sha256=request['bundle']['manifest_sha256'],
                              final_configuration=outcome.get('final_configuration'), finished_utc=now()))
        atomic_json(temporary/'receipt.json', receipt, immutable=True)
        temporary.rename(archive)
        verify_archive(archive, request_id)
        if receipt['execution_status'] in ('complete', 'interrupted') and request['cleanup_verified_success']:
            if work.is_symlink() or read_json(work/'owner.json') != marker or work.parent != scratch_root:
                raise ValueError('Scratch ownership differs; refusing cleanup')
            shutil.rmtree(work)
        return dict(archive=str(archive), receipt=receipt)
    finally:
        for sig, handler in archive_signals.items(): signal.signal(sig, handler)
