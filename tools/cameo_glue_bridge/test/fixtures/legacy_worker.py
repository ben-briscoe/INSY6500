#!/usr/bin/env python3
"""One bounded native Glue acquisition and verified archive; stdlib Python 3.10.

No physics, scheduler submission, daemon, automatic retry or relocated-ledger resume.
"""
import argparse
from dataclasses import asdict
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
import uuid
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True


def sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def relative(value):
    path = Path(value)
    if path.is_absolute() or not path.parts or '..' in path.parts:
        raise ValueError('Unsafe relative artifact path: ' + str(value))
    return path


def plain_file(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError('Expected regular non-symlink file: ' + str(path))
    return path


def verify_file(path, expected):
    path = plain_file(path)
    if not re.fullmatch('[0-9a-f]{64}', expected) or sha(path) != expected:
        raise ValueError('Artifact hash mismatch: ' + str(path))


def inventory(directory):
    result = {}
    for path in sorted(directory.rglob('*')):
        if path.is_symlink():
            raise ValueError('Output symlink is not an archive artifact: ' + str(path))
        if path.is_file():
            result[path.relative_to(directory).as_posix()] = dict(bytes=path.stat().st_size, sha256=sha(path))
        elif not path.is_dir():
            raise ValueError('Unsupported output file type: ' + str(path))
    return result


def verify_inventory(directory, expected, excluded=()):
    actual = inventory(directory)
    for name in excluded:
        actual.pop(name, None)
    if actual != expected:
        raise ValueError('Archive file set, size or hash differs from sealed outputs')


def verify_python(description):
    root = Path(description['path']).resolve(strict=True)
    manifest = root / 'manifest.json'
    verify_file(manifest, description['manifest_sha256'])
    files = json.loads(manifest.read_text())['files']
    for name, record in files.items():
        path = root / relative(name)
        verify_file(path, record['sha256'])
        if path.stat().st_size != record['bytes']:
            raise ValueError('Python source size differs: ' + str(path))
    for name in ['__init__.py', 'runner.py', 'design.py', 'runtime.py']:
        if 'optics_experiments/' + name not in files:
            raise ValueError('Required public Python module absent from frozen manifest')
    return root


def verify_release(description):
    root = Path(description['path']).resolve(strict=True)
    manifest_path = root / 'native-bundle.json'
    checksums_path = root / 'SHA256SUMS'
    verify_file(manifest_path, description['manifest_sha256'])
    verify_file(checksums_path, description['checksums_sha256'])
    manifest = json.loads(manifest_path.read_text())
    if manifest['closure_identity'] != description['closure_identity']:
        raise ValueError('Release closure identity differs')
    expected = {item['destination']: item['sha256'] for item in manifest['files']}
    expected['bin/gluecli'] = manifest['launcher_sha256']
    listed = {}
    for line in checksums_path.read_text().splitlines():
        value, separator, name = line.partition('  ')
        if not separator or name in listed:
            raise ValueError('Malformed or duplicate release checksum')
        listed[name] = value
    if listed != expected:
        raise ValueError('Release checksum list differs from its manifest')
    for name, value in expected.items():
        verify_file(root / relative(name), value)
    model_names = {Path(name).name: value for name, value in expected.items() if name.startswith('models/')}
    return root, expected, model_names


def configuration(path, expected, glue_xml_bytes, backend):
    verify_file(path, expected)
    raw = path.read_bytes()
    if len(raw) > 16 * 1024 * 1024 or b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:
        raise ValueError('Unsupported or excessive XML input')
    body = re.sub(br'^<\?xml[^>]*\?>', b'', raw, count=1)
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True, insert_pis=True))
    root = ET.fromstring(b'<RSIM>' + body + b'</RSIM>', parser=parser)
    # glue_xml_bytes itself inserts one newline between root-level sections.
    # Preserve comments, section text, attributes, inner whitespace and order.
    for section in root:
        if section.tail and section.tail.strip():
            raise ValueError('Non-whitespace data outside XML sections is unsupported')
        section.tail = None
    rebuilt = glue_xml_bytes(root)
    if rebuilt != raw or hashlib.sha256(rebuilt).hexdigest() != expected:
        raise ValueError('XML is not byte-identical after section-tail-only parsing')
    types = {element.get('type') for element in root.iter()}
    expected_type = 'Optics::FftSolverCufft' if backend == 'cuda' else 'Optics::FftSolverFftw'
    opposite_type = 'Optics::FftSolverFftw' if backend == 'cuda' else 'Optics::FftSolverCufft'
    if expected_type not in types or opposite_type in types:
        raise ValueError('Requested backend differs from the native XML compute model')
    libraries = [element.text for element in root.findall('./libraries/library')]
    if not libraries or set(libraries) - {'Optics', 'OpticsCuda'}:
        raise ValueError('XML requires a plugin outside this release closure')
    return root, raw


def hardware(backend):
    record = dict(hostname=os.uname().nodename, architecture=os.uname().machine,
                  kernel=os.uname().release, python=sys.version,
                  scheduler='slurm' if os.environ.get('SLURM_JOB_ID') else 'direct-development',
                  scheduler_environment={key: os.environ[key] for key in
                      ['SLURM_JOB_ID', 'SLURM_JOB_NODELIST', 'SLURM_JOB_GPUS', 'SLURM_STEP_GPUS',
                       'CUDA_VISIBLE_DEVICES', 'CUDA_DEVICE_ORDER'] if key in os.environ})
    if backend == 'cuda':
        args = ['nvidia-smi', '--query-gpu=index,uuid,name,driver_version,memory.total', '--format=csv,noheader']
        result = subprocess.run(args, capture_output=True, text=True, timeout=10)
        record['gpu_query'] = dict(command=args, returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        if result.returncode:
            raise ValueError('CUDA hardware/driver identity could not be recorded')
    return record


class OutputLimit(RuntimeError):
    pass


class WorkerInterrupted(RuntimeError):
    pass


def resume_archive(final, request_identity, request_sha):
    receipt_path = final / 'transport-receipt.json'
    verify_file(receipt_path, plain_file(final / 'transport-receipt.sha256').read_text().strip())
    receipt = json.loads(receipt_path.read_text())
    if (receipt['request_identity'] != request_identity or receipt['request_sha256'] != request_sha
            or receipt['transport_status'] != 'verified'):
        raise ValueError('Archive receipt belongs to a different request or is not verified')
    manifest = final / 'transport-files.json'
    verify_file(manifest, receipt['files_manifest_sha256'])
    verify_inventory(final, json.loads(manifest.read_text())['files'],
                     ['transport-files.json', 'transport-receipt.json', 'transport-receipt.sha256'])
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path)
    parser.add_argument('--validate-only', action='store_true', help='Verify inputs and print identity; no directories, acquisition or GPU query')
    args = parser.parse_args()
    request_path = plain_file(args.request.resolve())
    request_bytes = request_path.read_bytes()
    request = json.loads(request_bytes)
    request_sha = hashlib.sha256(request_bytes).hexdigest()
    if request.get('schema') != 'mcao-native-worker-request-v1':
        raise ValueError('Unsupported transport request schema')
    verify_file(Path(__file__), request['worker_sha256'])
    if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,79}', request['run_id']):
        raise ValueError('run_id must be a short simple filename component')
    if request['backend'] not in ('cpu', 'cuda'):
        raise ValueError('Unknown backend')
    timeout = float(request['caps']['timeout_s'])
    max_bytes = request['caps']['max_output_bytes']
    if (not math.isfinite(timeout) or timeout <= 0 or isinstance(max_bytes, bool)
            or not isinstance(max_bytes, int) or max_bytes <= 0):
        raise ValueError('Finite positive timeout and integer byte cap are required')
    if type(request.get('cleanup_verified_success', False)) is not bool:
        raise ValueError('cleanup_verified_success must be Boolean')
    python_root = verify_python(request['python'])
    sys.path.insert(0, str(python_root))
    from optics_experiments.design import fingerprint
    from optics_experiments.runner import GlueRunner, atomic_json, glue_xml_bytes
    from optics_experiments.runtime import library_hashes
    request_identity = fingerprint(request)
    release, release_files, model_hashes = verify_release(request['release'])
    if library_hashes(release / 'models') != model_hashes:
        raise ValueError('Unexpected or modified model library in release')
    xml_path = Path(request['xml']['path']).resolve(strict=True)
    xml, raw_xml = configuration(xml_path, request['xml']['sha256'], glue_xml_bytes, request['backend'])
    extra_inputs = []
    names = {'bench.xml'}
    for item in request.get('inputs', []):
        input_name = relative(item['name'])
        if len(input_name.parts) != 1 or str(input_name) in names:
            raise ValueError('Supporting inputs need distinct plain filenames')
        names.add(str(input_name))
        path = Path(item['path']).resolve(strict=True)
        verify_file(path, item['sha256'])
        extra_inputs.append((path, input_name))
    if len(raw_xml) + len(request_bytes) + sum(path.stat().st_size for path, _ in extra_inputs) >= max_bytes:
        raise ValueError('Staged input bytes already exhaust the requested scratch/output cap')
    scratch_root = Path(request['scratch_root']).resolve(strict=True)
    archive_root = Path(request['archive_root']).resolve(strict=True)
    if (not scratch_root.is_dir() or not archive_root.is_dir() or scratch_root == archive_root
            or scratch_root in archive_root.parents or archive_root in scratch_root.parents):
        raise ValueError('Scratch/archive roots must be existing separate directories')
    run_name = request['run_id'] + '-' + request_identity[:16]
    work = scratch_root / run_name
    final = archive_root / run_name
    if args.validate_only:
        print(json.dumps(dict(status='validated-only', request_identity=request_identity,
                              scratch=str(work), archive=str(final))))
        return 0
    if final.exists():
        receipt = resume_archive(final, request_identity, request_sha)
        print(json.dumps(dict(status='archive-resumed', archive=str(final), receipt=receipt)))
        return 0 if receipt['execution_status'] == 'complete' else 2
    # Never reinterpret an old running/failed ledger as permission to rerun.
    if work.exists():
        raise ValueError('Scratch run already exists without verified archive; inspect it explicitly, do not automatically retry')
    required_free = max_bytes + 16 * 1024 * 1024
    free_space = {str(path): shutil.disk_usage(path).free for path in [scratch_root, archive_root]}
    if any(free < required_free for free in free_space.values()):
        raise ValueError('Scratch/archive needs the byte budget plus 16 MiB metadata headroom before launch: ' + json.dumps(free_space))
    requested_visibility = request['cuda_visible_devices']
    if not isinstance(requested_visibility, str) or not requested_visibility:
        raise ValueError('Explicit CUDA_VISIBLE_DEVICES string is required, including -1 for CPU')
    if request['backend'] == 'cpu' and requested_visibility != '-1':
        raise ValueError('CPU requests must explicitly hide GPUs with CUDA_VISIBLE_DEVICES=-1')
    if request['backend'] == 'cuda' and not re.fullmatch(r'(?:\d+|GPU-[A-Za-z0-9-]+|MIG-[A-Za-z0-9/-]+)', requested_visibility):
        raise ValueError('CUDA request must select exactly one GPU index or GPU/MIG identity')
    inherited_visibility = os.environ.get('CUDA_VISIBLE_DEVICES')
    if os.environ.get('SLURM_JOB_ID') and inherited_visibility is None:
        raise ValueError('Slurm job has no GPU visibility binding; worker will not select a physical GPU itself')
    if inherited_visibility is not None and inherited_visibility != requested_visibility:
        raise ValueError('Requested device visibility conflicts with inherited scheduler/environment selection')
    os.environ['CUDA_VISIBLE_DEVICES'] = requested_visibility
    host = hardware(request['backend'])
    work.mkdir(mode=0o700, exist_ok=False)
    marker = dict(request_identity=request_identity, request_sha256=request_sha, uid=os.getuid(), scratch=str(work))
    atomic_json(work / 'owner.json', marker)
    (work / 'worker-request.json').write_bytes(request_bytes)
    (work / 'input').mkdir()
    (work / 'input/bench.xml').write_bytes(raw_xml)
    for source, input_name in extra_inputs:
        shutil.copyfile(source, work / 'input' / input_name)
    atomic_json(work / 'hardware.json', host)
    atomic_json(work / 'startup-storage.json', dict(required_free_bytes=required_free, available_bytes=free_space))
    status = dict(request_identity=request_identity, request_sha256=request_sha,
                  release_closure_identity=request['release']['closure_identity'],
                  release_manifest_sha256=request['release']['manifest_sha256'],
                  execution_status='running', runner_result=None,
                  started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    atomic_json(work / 'worker-outcome.json', status)
    provenance = dict(worker_request_identity=request_identity, release=request['release'],
                      python=request['python'], backend=request['backend'], hardware=host,
                      worker_sha256=request['worker_sha256'])
    artifacts = [release / relative(name) for name in release_files]
    artifacts += [release / 'native-bundle.json', release / 'SHA256SUMS', python_root / 'manifest.json']
    stop = threading.Event()
    breach = {}

    def monitor():
        while not stop.wait(.25):
            try:
                size = sum(path.stat().st_size for path in work.rglob('*') if path.is_file())
                if size <= max_bytes:
                    continue
                breach.update(reason='max_output_bytes', observed_bytes=size, limit_bytes=max_bytes)
            except OSError as error:
                breach.update(reason='output-monitor-error', error=str(error))
            os.kill(os.getpid(), signal.SIGUSR1)
            return

    def interrupt_for_cap(signum, frame):
        stop.set()
        raise OutputLimit('Scratch byte monitoring stopped acquisition: ' + json.dumps(breach))

    previous_handler = signal.signal(signal.SIGUSR1, interrupt_for_cap)
    def interrupt_worker(signum, frame):
        stop.set()
        # Let the public Runner finish draining its process group without a
        # repeated termination signal interrupting that cleanup itself.
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        raise WorkerInterrupted('Worker received ' + signal.Signals(signum).name)

    previous_termination = {sig: signal.signal(sig, interrupt_worker) for sig in [signal.SIGTERM, signal.SIGHUP]}
    watcher = threading.Thread(target=monitor, name='scratch-byte-cap', daemon=True)
    started = time.monotonic()
    original_cwd = Path.cwd()
    try:
        os.chdir(work / 'input')
        runner = GlueRunner(release / 'bin/gluecli', release / 'models', provenance=provenance,
                            timeout_s=timeout, runtime_artifacts=artifacts)
        watcher.start()
        result = runner.run(xml, work / 'acquisition', replay_key=request_identity, allow_retry=False)
        status['runner_result'] = asdict(result)
        status['execution_status'] = result.execution_status
    except BaseException as error:
        status['execution_status'] = ('output-limit' if breach else
            'interrupted' if isinstance(error, (WorkerInterrupted, KeyboardInterrupt)) else 'worker-error')
        status['error'] = dict(type=type(error).__name__, message=str(error))
        (work / 'worker-error.txt').write_text(traceback.format_exc())
    finally:
        stop.set()
        if watcher.is_alive():
            watcher.join(timeout=2)
        signal.signal(signal.SIGUSR1, previous_handler)
        for sig, handler in previous_termination.items():
            signal.signal(sig, handler)
        os.chdir(original_cwd)
    status['wall_s'] = time.monotonic() - started
    status['finished_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    if breach:
        status['output_limit'] = breach
        status['execution_status'] = 'output-limit'
    # Recheck identities after execution; do not qualify changed dependencies.
    try:
        verify_release(request['release'])
        verify_python(request['python'])
        configuration(work / 'input/bench.xml', request['xml']['sha256'], glue_xml_bytes, request['backend'])
    except Exception as error:
        status['execution_status'] = 'postrun-integrity-failure'
        status['integrity_error'] = str(error)
    atomic_json(work / 'worker-outcome.json', status)
    files = inventory(work)
    if sum(item['bytes'] for item in files.values()) > max_bytes:
        status['execution_status'] = 'output-limit'
        atomic_json(work / 'worker-outcome.json', status)
        files = inventory(work)
    staging = archive_root / ('.' + run_name + '.staging-' + uuid.uuid4().hex)
    shutil.copytree(work, staging, symlinks=False)
    verify_inventory(staging, files)
    verify_inventory(work, files)
    atomic_json(staging / 'transport-files.json', dict(schema='mcao-worker-files-v1', files=files))
    receipt = dict(schema='mcao-worker-transport-v1', transport_status='verified',
                   execution_status=status['execution_status'], request_identity=request_identity,
                   request_sha256=request_sha, release_closure_identity=request['release']['closure_identity'],
                   release_manifest_sha256=request['release']['manifest_sha256'],
                   xml_sha256=request['xml']['sha256'], python_manifest_sha256=request['python']['manifest_sha256'],
                   files_manifest_sha256=sha(staging / 'transport-files.json'),
                   original_scratch=str(work), final_archive=str(final),
                   completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    atomic_json(staging / 'transport-receipt.json', receipt)
    (staging / 'transport-receipt.sha256').write_text(sha(staging / 'transport-receipt.json') + '\n')
    if final.exists():
        raise ValueError('Archive appeared during execution; preserve staging and scratch for review')
    staging.rename(final)
    resume_archive(final, request_identity, request_sha)
    if request.get('cleanup_verified_success', False) and status['execution_status'] == 'complete':
        if (work.is_symlink() or json.loads((work / 'owner.json').read_text()) != marker
                or marker['uid'] != os.getuid() or work.parent != scratch_root):
            raise ValueError('Refusing cleanup of unverified ownership/path')
        shutil.rmtree(work)
    print(json.dumps(dict(status='archived', archive=str(final), receipt=receipt)))
    return 0 if status['execution_status'] == 'complete' else 2


if __name__ == '__main__':
    raise SystemExit(main())
