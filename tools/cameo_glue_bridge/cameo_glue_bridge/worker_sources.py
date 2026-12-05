"""Local client updates can prepare against an explicitly pinned worker release."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from .contracts import canonical, digest, validate_policy


def selected_sources(profile):
    """Read only source bytes admitted by the unchanged deployment policy."""
    if 'bridge_source_root' not in profile:return None
    configured=profile['bridge_source_root']
    if not isinstance(configured,str) or '\n' in configured or '\r' in configured:
        raise ValueError('Expected an absolute local bridge source directory')
    root=Path(configured).expanduser()
    if not root.is_absolute() or '..' in root.parts or root.is_symlink() or not root.is_dir():
        raise ValueError('Expected an absolute local bridge source directory without symlinks or parent traversal')
    policy=validate_policy(profile['deployment'])
    closure=policy.get('bridge_sources',{})
    if not {'__init__.py','contracts.py','layout_campaign.py'} <= closure.keys():
        raise ValueError('An explicit worker source closure is required')
    sources={}
    for name,checksum in closure.items():
        digest(checksum)
        file=root/name
        if Path(name).name!=name or not name.endswith('.py') or file.is_symlink() or not file.is_file():
            raise ValueError('Local bridge source differs from the deployed closure')
        wire=file.read_bytes()
        if hashlib.sha256(wire).hexdigest()!=checksum:
            raise ValueError('Local bridge source differs from the deployed closure')
        sources[name]=wire
    return sources


_BOOTSTRAP='''import json,sys
sys.path.insert(0,sys.argv[1])
request=json.load(sys.stdin)
try:
 if request['operation']=='prepare':
  from cameo_glue_bridge.layout_campaign import prepare
  result=prepare(request['study'],request['profile'],request['output'])
 else:
  from cameo_glue_bridge.contracts import validate_campaign
  result=validate_campaign(request['campaign'],request['profile']['deployment'])
 print(json.dumps(result,allow_nan=False))
except Exception as error:
 sys.stderr.write(str(error))
 raise SystemExit(1)
'''


def run_pinned(profile,operation,**arguments):
    """Run the verified release's own preparer/validator in a fresh local process.

    A private snapshot contains exactly the admitted files. The current client
    and its imports cannot replace any part of the selected worker implementation.
    This does not connect to the cluster or initialize a simulation.
    """
    if operation not in ('prepare','validate'):raise ValueError('Unknown pinned worker operation')
    sources=selected_sources(profile)
    if sources is None:raise ValueError('An explicit local worker source directory is required')
    selected=deepcopy(profile);selected.pop('bridge_source_root')
    request=dict(operation=operation,profile=selected,**arguments)
    with tempfile.TemporaryDirectory(prefix='glue-pinned-worker-') as temporary:
        package=Path(temporary)/'cameo_glue_bridge';package.mkdir(mode=0o700)
        for name,wire in sources.items():(package/name).write_bytes(wire)
        result=subprocess.run([sys.executable,'-B','-c',_BOOTSTRAP,temporary],
            input=canonical(request),text=True,capture_output=True)
    if result.returncode:
        raise ValueError('Pinned worker '+operation+' failed: '+result.stderr.strip()[:2000])
    return json.loads(result.stdout)


def validate_profile_campaign(campaign,profile):
    if 'bridge_source_root' in profile:
        return run_pinned(profile,'validate',campaign=campaign)
    from .contracts import validate_campaign
    return validate_campaign(campaign,profile['deployment'])
