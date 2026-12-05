"""Start/reuse the local console independently of the Cameo JVM lifetime."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request

from .contracts import atomic_json,identity,read_json,sha
from .transport import validate_client


def properties(path,record):
    # Only locally generated URL/token, never SSH credentials. Java reads this
    # same private Linux file through the user's WSL UNC share.
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    if p.is_symlink():raise ValueError('Session properties cannot be a symlink')
    wire='url='+record['url']+'\ntoken='+record['token']+'\n'
    temporary=p.with_name('.'+p.name+'.'+str(os.getpid()))
    fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,'w')as out:out.write(wire)
        os.replace(temporary,p)
    finally:temporary.unlink(missing_ok=True)


def health(record,profile_id):
    if record.get('profile_id')!=profile_id or not re.fullmatch(r'http://127\.0\.0\.1:[0-9]+/',record.get('url','')):
        return False
    request=urllib.request.Request(record['url']+'api/health',headers={'Authorization':'Bearer '+record['token']})
    try:
        with urllib.request.urlopen(request,timeout=2)as response:
            return json.loads(response.read())==dict(service='cameo-glue-console-v1',profile_id=profile_id)
    except (OSError,ValueError):return False


def load_model(state,model,element):
    # Legacy exported AO studies are an explicit optional adapter. Ordinary
    # portable studies never import their domain-specific textual reader.
    if not isinstance(element, str) or not element.strip():
        raise ValueError('Choose the explicit study element for a textual study export')
    from .model_export import export
    wire=Path(model).read_bytes()
    if len(wire)>8*1024**2:raise ValueError('Model snapshot exceeds8MiB')
    key=hashlib.sha256(wire).hexdigest();directory=Path(state)/'models';directory.mkdir(parents=True,exist_ok=True,mode=0o700)
    target=directory/(key+'.sysml')
    if target.exists():
        if target.is_symlink()or target.read_bytes()!=wire:raise ValueError('Stored model snapshot changed')
    else:
        fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb')as output:output.write(wire)
    definition=export(target,element)
    atomic_json(Path(state)/'current-study.json',dict(model_relative='models/'+key+'.sysml',definition=definition))
    return definition


def launch(profile,state,session,session_properties,*,model=None,element=None,study_definition=None):
    profile=Path(profile).resolve();description=validate_client(read_json(profile));state=Path(state).resolve()
    state.mkdir(parents=True,exist_ok=True,mode=0o700)
    if state.is_symlink()or os.name=='posix'and state.stat().st_mode&0o077:
        raise ValueError('Console state must be a private user-owned directory')
    if model is not None:load_model(state,model,element)
    if study_definition is not None:
        from .layout_sampling import validate_definition
        selected=Path(study_definition).resolve()
        validate_definition(read_json(selected))
        atomic_json(state/'current-layout-study.json',dict(path=str(selected)))
    session=Path(session).resolve();profile_id=identity(description)
    if session.exists():
        old=read_json(session,65536)
        if health(old,profile_id):
            properties(session_properties,old)
            return dict(status='existing-console',url=old['url'],profile_id=profile_id,model_element=element if model else None)
        pid=old.get('pid')
        if type(pid)is int and Path('/proc',str(pid)).exists():
            stat=Path('/proc',str(pid),'stat');boot=Path('/proc/sys/kernel/random/boot_id')
            same_start=old.get('process_start_ticks')==stat.read_text().rsplit(')',1)[1].split()[19]
            same_boot=boot.exists()and old.get('boot_id')==boot.read_text().strip()
            if same_start and same_boot:
                raise ValueError('An existing console process is not responding or belongs to another profile; inspect it before starting another')
    argv=[sys.executable,str(Path(__file__).resolve().parents[1]/'bridge.py'),'serve',
          '--profile',str(profile),'--state-directory',str(state),'--session-file',str(session)]
    environment=os.environ.copy();environment.update(PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    with (state/'console-process.log').open('ab')as log:
        child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                               env=environment,start_new_session=True)
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        if child.poll()is not None:raise RuntimeError('Console exited; inspect the local console-process.log (no passwords are logged)')
        if session.exists():
            record=read_json(session,65536)
            if record.get('pid')==child.pid and health(record,profile_id):
                properties(session_properties,record)
                return dict(status='console-started',url=record['url'],profile_id=profile_id,
                            pid=child.pid,model_element=element if model else None)
        time.sleep(.2)
    raise RuntimeError('Console launch observation timed out; inspect the same process, do not start a duplicate')
