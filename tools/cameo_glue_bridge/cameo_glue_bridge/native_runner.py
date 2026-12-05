"""Checkpointed execution of ordinary Glue Core configurations and optional libraries.

This is the domain-neutral process/integrity layer extracted from the study
runner. Native Glue owns model construction, time stepping and all physics.
No Optics Python package or model-library family is required.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import os
import signal
from pathlib import Path
import subprocess
import time

from .contracts import atomic_json, canonical as canonical_json, identity as fingerprint
from .layout import xml_bytes as glue_xml_bytes


@dataclass(frozen=True)
class RunResult:
    identity: str
    attempt: int
    directory: str
    execution_status: str
    returncode: int | None
    process_wall_s: float
    output_bytes: int
    resumed: bool = False
    artifacts_manifest_sha256: str | None = None


def _file_digest(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _seal_outputs(directory):
    """Record original process outputs; later scoring artifacts are separate."""
    files={}
    for path in sorted(directory.rglob('*')):
        if path.is_symlink():
            raise ValueError('Process output must not alias mutable external files: '+str(path))
        if path.is_file():
            files[path.relative_to(directory).as_posix()] = dict(bytes=path.stat().st_size,sha256=_file_digest(path))
    manifest=directory/'output-artifacts.json'
    atomic_json(manifest,dict(schema='glue-native-output-artifacts-v1',files=files))
    return _file_digest(manifest)


def _verify_outputs(directory, expected):
    manifest=directory/'output-artifacts.json'
    if not expected:
        raise ValueError('Legacy completed checkpoint lacks output-integrity evidence; use a new run directory')
    if not manifest.is_file() or _file_digest(manifest)!=expected:
        raise ValueError('Completed checkpoint output manifest is missing or changed')
    payload=json.loads(manifest.read_text())
    if payload.get('schema')!='glue-native-output-artifacts-v1' or not payload.get('files'):
        raise ValueError('Invalid completed output manifest')
    for relative, description in payload['files'].items():
        path=directory/relative
        if (Path(relative).is_absolute() or '..' in Path(relative).parts or path.is_symlink()
                or not path.is_file() or path.stat().st_size!=description['bytes']
                or _file_digest(path)!=description['sha256']):
            raise ValueError('Completed process output is missing or changed: '+relative)


class GlueRunner:
    """One process at a time; caller controls bounded campaign parallelism.

    A successful process is only an execution result. Physics/calibration/data
    qualification is a separate recorded decision, never inferred from exit 0.
    Previous attempts are immutable and remain in the run's attempt ledger.
    """
    def __init__(self, executable, library_directory, *, provenance, timeout_s=300, runtime_artifacts=()):
        self.executable = Path(executable).resolve()
        self.library_directory = Path(library_directory).resolve()
        self.timeout_s = float(timeout_s)
        if not self.executable.is_file() or not os.access(self.executable, os.X_OK):
            raise ValueError('An executable Glue runner/wrapper is required')
        if not self.library_directory.is_dir():
            raise ValueError('Model library directory does not exist')
        if not 0 < self.timeout_s < float('inf') or not isinstance(provenance, dict) or not provenance:
            raise ValueError('Finite timeout and software/dependency provenance are required')
        self.provenance = json.loads(canonical_json(provenance))
        self.provenance['runner_sha256'] = hashlib.sha256(self.executable.read_bytes()).hexdigest()
        self.provenance['model_libraries_sha256'] = self._library_hashes()
        # Standard wrappers invoke a separate Glue executable and Core library.
        # Supply these (and dependency manifests) explicitly; parsing arbitrary
        # shell wrappers cannot reliably discover a dynamic-loader closure.
        artifacts = [Path(path).resolve() for path in runtime_artifacts]
        if any(not path.is_file() for path in artifacts):
            raise ValueError('Runtime artifact is missing')
        self.provenance['runtime_artifacts_sha256'] = {
            str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in artifacts}
        self._provenance_identity = fingerprint(self.provenance)

    def _library_hashes(self):
        paths = sorted(path for path in self.library_directory.iterdir() if path.is_file()
                       and (path.name.endswith(('.dll', '.dylib', '.so')) or '.so.' in path.name))
        return {path.name: _file_digest(path) for path in paths}

    def verify_runtime(self):
        if fingerprint(self.provenance) != self._provenance_identity:
            raise ValueError('Runner provenance was modified after initialization')
        if hashlib.sha256(self.executable.read_bytes()).hexdigest() != self.provenance['runner_sha256']:
            raise ValueError('Glue runner/wrapper changed after initialization')
        if self._library_hashes() != self.provenance['model_libraries_sha256']:
            raise ValueError('Model libraries changed after initialization; create a new runner/provenance')
        for name, expected in self.provenance['runtime_artifacts_sha256'].items():
            path = Path(name)
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError('Runtime artifact changed after initialization: '+name)

    def run(self, configuration, directory, *, replay_key, allow_retry=False):
        self.verify_runtime()
        directory = Path(directory).resolve()
        directory.mkdir(parents=True, exist_ok=True)
        config_bytes = glue_xml_bytes(configuration)
        identity = fingerprint(dict(schema='glue-native-run-v1', replay_key=replay_key,
                                    configuration_sha256=hashlib.sha256(config_bytes).hexdigest(),
                                    provenance=self.provenance))
        ledger_path = directory/'attempts.json'
        # An OS advisory lock is released after crashes, permitting clean resume.
        # This intentionally serializes callers attempting the same run path.
        with (directory/'.run.lock').open('a+b') as lock:
            _lock(lock)
            try:
                ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else dict(identity=identity, attempts=[])
                if ledger['identity'] != identity:
                    raise ValueError('Run directory belongs to different configuration or software provenance')
                if ledger['attempts']:
                    last = ledger['attempts'][-1]
                    if last['execution_status'] == 'complete':
                        output = Path(last['directory'])
                        if (output!=directory/f"attempt-{last['attempt']:04d}"
                                or not output.is_dir() or not (output/'execution.json').is_file()):
                            raise ValueError('Completed checkpoint has missing execution evidence')
                        if json.loads((output/'execution.json').read_text())!=last:
                            raise ValueError('Completed checkpoint execution evidence differs from its ledger')
                        _verify_outputs(output,last.get('artifacts_manifest_sha256'))
                        return RunResult(**(last | dict(resumed=True)))
                    if last['execution_status'] == 'running':
                        last['execution_status'] = 'interrupted'
                        last['returncode'] = None
                        atomic_json(ledger_path, ledger)
                    if not allow_retry:
                        raise ValueError('Previous execution failed/interrupted; explicit retry policy is required')
                attempt = len(ledger['attempts'])+1
                output = directory/f'attempt-{attempt:04d}'
                output.mkdir(exist_ok=False)
                config_path = output/'bench.xml'
                config_path.write_bytes(config_bytes)
                argv = [str(self.executable), '-p', str(self.library_directory), '-i', str(config_path), '-o', str(output)]
                record = RunResult(identity, attempt, str(output), 'running', None, 0., 0)
                ledger['attempts'].append(asdict(record))
                atomic_json(ledger_path, ledger)
                atomic_json(output/'request.json', dict(identity=identity, replay_key=replay_key,
                                                       argv=argv, provenance=self.provenance))
                started = time.monotonic()
                status, returncode = 'launch-error', None
                try:
                    with (output/'runner.log').open('wb') as log:
                        returncode = _execute(argv, log, self.timeout_s)
                    status = 'complete' if returncode == 0 else 'process-failure'
                except subprocess.TimeoutExpired:
                    status = 'timeout'
                except OSError as error:
                    (output/'launch-error.txt').write_text(str(error)+'\n')
                elapsed = time.monotonic()-started
                size = sum(path.stat().st_size for path in output.rglob('*') if path.is_file())
                digest=_seal_outputs(output)
                record = RunResult(identity, attempt, str(output), status, returncode, elapsed, size,
                                   artifacts_manifest_sha256=digest)
                atomic_json(output/'execution.json', asdict(record))
                ledger['attempts'][-1] = asdict(record)
                atomic_json(ledger_path, ledger)
                return record
            finally:
                _unlock(lock)


def _execute(argv, log, timeout_s):
    options = dict(stdout=log, stderr=subprocess.STDOUT)
    if os.name == 'nt':
        options['creationflags'] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        options['start_new_session'] = True
    process = subprocess.Popen(argv, **options)
    try:
        return process.wait(timeout=timeout_s)
    except BaseException:
        # Wrappers can have a child gluecli process. Killing just the wrapper
        # would leave a timed-out simulation occupying the GPU indefinitely.
        if os.name == 'nt':
            subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                           stdout=log, stderr=subprocess.STDOUT, check=False)
            if process.poll() is None:
                process.kill()
        else:
            try:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
                # The wrapper may exit before a stubborn descendant; the group
                # still belongs exclusively to this run and must be drained.
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        process.wait()
        raise


def _lock(stream):
    if os.name == 'nt':
        import msvcrt
        stream.seek(0)
        if not stream.read(1):
            stream.write(b'0'); stream.flush()
        stream.seek(0)
        msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
    else:
        import fcntl
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)


def _unlock(stream):
    if os.name == 'nt':
        import msvcrt
        stream.seek(0)
        msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
