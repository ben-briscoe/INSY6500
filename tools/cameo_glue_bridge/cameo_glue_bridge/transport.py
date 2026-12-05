"""SSH client using locally authenticated OpenSSH; no password field/storage."""
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import socket as socketlib
import stat
import subprocess
import tarfile
import tempfile
import threading
import time

from .contracts import canonical, digest, read_json, validate_policy


def validate_username(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_.@\\-]{1,160}',value):
        raise ValueError('Invalid SSH username')
    return value


def validate_client(profile):
    if profile.get('schema') != 'cameo-glue-client-v1': raise ValueError('Unsupported SSH client profile')
    if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9.-]{0,252}',profile.get('host','')):
        raise ValueError('Expected one explicit SSH host/IP')
    validate_username(profile.get('user',''))
    if type(profile.get('port',22)) is not int or not 1 <= profile.get('port',22) <= 65535:
        raise ValueError('Invalid SSH port')
    for key in ('remote_python','remote_module_root','remote_policy'):
        p=profile.get(key,'')
        if not Path(p).is_absolute() or '\n' in p or '\r' in p or '..' in Path(p).parts:
            raise ValueError('Invalid remote deployment path: '+key)
    socket=Path(profile['control_path']).expanduser()
    if not socket.is_absolute() or socket.is_symlink(): raise ValueError('Expected an absolute local control socket path')
    validate_policy(profile['deployment'])
    algorithms=profile.get('ssh_algorithms',{})
    allowed={'KexAlgorithms':'ecdh-sha2-nistp256','HostKeyAlgorithms':'ecdsa-sha2-nistp256','Ciphers':'aes256-gcm@openssh.com'}
    if not isinstance(algorithms,dict)or any(allowed.get(k)!=v for k,v in algorithms.items()):
        raise ValueError('Unsupported site SSH algorithm override')
    return profile


class SshClient:
    def __init__(self, profile, *, run=subprocess.run, popen=subprocess.Popen):
        self.profile=validate_client(profile); self.run=run; self.popen=popen
        self.configured_profile=dict(self.profile)

    def select_username(self,user):
        """Choose a local login identity without rewriting the deployment profile."""
        user=validate_username(user)
        if user==self.profile['user']:return
        if self.connected():
            raise ValueError('Disconnect the current SSH session before changing its username')
        selected=dict(self.configured_profile,user=user)
        if user!=self.configured_profile['user']:
            original=Path(self.configured_profile['control_path']).expanduser()
            identity=canonical(dict(host=selected['host'],port=selected.get('port',22),
                                    user=user,control_path=str(original)))
            name='glue-'+hashlib.sha256(identity.encode()).hexdigest()[:24]+'.sock'
            selected['control_path']=str(original.with_name(name))
        self.profile=validate_client(selected)

    def args(self):
        p=self.profile
        return ['ssh','-p',str(p.get('port',22)),'-l',p['user'],
                '-S',str(Path(p['control_path']).expanduser()),'-o','ControlMaster=no',
                '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
                '-o','ConnectTimeout=10','-o','ConnectionAttempts=1']

    @staticmethod
    def local_environment():
        """Use host OpenSSH libraries without changing the simulator environment."""
        environment=os.environ.copy()
        for name in ('LD_LIBRARY_PATH','LD_PRELOAD'):
            environment.pop(name,None)
        return environment

    def connected(self):
        result=self.run(self.args()+['-O','check',self.profile['host']],stdin=subprocess.DEVNULL,
                        capture_output=True,text=True,timeout=15,env=self.local_environment())
        return result.returncode==0

    def disconnect(self):
        """Close only this profile's SSH master; Slurm owns accepted jobs."""
        host=self.profile['host']
        if not self.connected():
            return dict(status='already-disconnected',connected=False,host=host)
        result=self.run(self.args()+['-O','exit',host],stdin=subprocess.DEVNULL,
                        capture_output=True,text=True,timeout=15,env=self.local_environment())
        # The master can take a moment to remove its control socket. A lost
        # exit response is also harmless when the configured master is gone.
        for attempt in range(3):
            if not self.connected():
                return dict(status='disconnected',connected=False,host=host)
            if result.returncode:
                raise RuntimeError('Could not close the configured SSH connection: '+result.stderr.strip()[:1000])
            if attempt<2:time.sleep(.1)
        raise RuntimeError('The configured SSH connection is still active; check its status before trying again')

    def open_login_terminal(self,*,user=None):
        """The user types a password in local OpenSSH's TTY, never the web UI."""
        if user is not None:self.select_username(user)
        identity=dict(user=self.profile['user'],host=self.profile['host'])
        if self.connected():return dict(status='already-connected',**identity,
            password_handling='Existing locally authenticated SSH connection reused')
        p=self.profile; socket=Path(p['control_path']).expanduser()
        socket.parent.mkdir(exist_ok=True,parents=True,mode=0o700)
        if os.name=='posix' and socket.parent.stat().st_mode & 0o077:
            raise ValueError('SSH control socket directory must be private (mode0700)')
        if os.name=='posix':self._remove_dead_control_socket(socket)
        args=['ssh','-p',str(p.get('port',22)),'-l',p['user'],'-M','-S',str(socket),
              '-o','ControlPersist=28800','-o','StrictHostKeyChecking=ask',
              '-o','ConnectTimeout=10','-o','ConnectionAttempts=1','-o','NumberOfPasswordPrompts=1',
              '-o','ServerAliveInterval=30','-o','ServerAliveCountMax=3','-fNT',p['host']]
        for key,value in p.get('ssh_algorithms',{}).items():args[-1:-1]=['-o',key+'='+value]
        if os.environ.get('WSL_DISTRO_NAME'):
            # wt.exe is an ordinary local Windows terminal; the SSH prompt stays
            # on the user's machine, separate from browser/assistant transcripts.
            terminal=['wt.exe','new-tab','--title','Glue cluster login','wsl.exe','--distribution',os.environ['WSL_DISTRO_NAME'],'--exec']
        elif os.name=='nt':
            raise ValueError('Use the documented WSL console launcher on Windows for OpenSSH multiplexing')
        else:
            terminal=['x-terminal-emulator','-e']
        self.popen(terminal+args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                   start_new_session=True,env=self.local_environment())
        return dict(status='local-login-terminal-opened',**identity,
            password_handling='Type only in the local SSH window; no password enters the model, browser or campaign records.')

    @staticmethod
    def _remove_dead_control_socket(path):
        """Retire only an old owned socket that has no local listener."""
        try:previous=path.lstat()
        except FileNotFoundError:return
        if not stat.S_ISSOCK(previous.st_mode) or previous.st_uid!=os.getuid():
            raise ValueError('Existing SSH control path is not an owned Unix socket; left unchanged')
        if time.time()-previous.st_mtime<30:
            raise ValueError('SSH control socket is recent; finish the existing login before reconnecting')
        # A failed mux check alone can also mean a busy or starting master.
        # Only a refused local connection establishes that no listener remains.
        try:
            with socketlib.socket(socketlib.AF_UNIX,socketlib.SOCK_STREAM) as probe:
                probe.settimeout(1)
                probe.connect(str(path))
        except OSError as error:
            if error.errno==errno.ENOENT:return
            if error.errno!=errno.ECONNREFUSED:
                raise ValueError('Could not confirm the SSH control socket is stale; left unchanged') from error
        else:
            raise ValueError('SSH control socket still accepts connections; finish the existing session first')
        try:current=path.lstat()
        except FileNotFoundError:return
        if (current.st_dev,current.st_ino,current.st_mode,current.st_uid,current.st_mtime_ns)!=(
                previous.st_dev,previous.st_ino,previous.st_mode,previous.st_uid,previous.st_mtime_ns):
            raise ValueError('SSH control path changed while checking it; left unchanged')
        path.unlink()

    def invoke(self, operation, *, campaign_id=None, campaign=None):
        if operation not in ('register','submit','status','cancel','list','overview'): raise ValueError('Unknown campaign operation')
        p=self.profile
        args=['env','PYTHONDONTWRITEBYTECODE=1','PYTHONPATH='+p['remote_module_root'],p['remote_python'],
              '-m','cameo_glue_bridge.remote','--policy',p['remote_policy'],operation]
        if operation not in ('register','list','overview'): args += ['--campaign',digest(campaign_id)]
        result=self.run(self.args()+[p['host'],shlex.join(args)],
                        input=canonical(campaign) if operation=='register' else '',
                        capture_output=True,text=True,timeout=120,env=self.local_environment())
        if result.returncode: raise RuntimeError('SSH campaign operation failed: '+result.stderr.strip()[:1000])
        if len(result.stdout)>64*1024*1024: raise ValueError('Remote status response exceeded its limit')
        return json.loads(result.stdout)

    def retrieve(self,campaign_id,destination,*,max_bytes=10*1024**3,progress=None,case_start=0,case_count=None):
        """Keep bulk data out of HTTP/JSON and never extract remote paths locally."""
        from .contracts import atomic_json,positive_int,sha
        from .retrieval import verify_download,validate_case_request,MAX_MANIFEST_BYTES
        import uuid
        campaign_id=digest(campaign_id);positive_int(max_bytes,'retrieval byte limit',1024**4)
        validate_case_request(case_start,case_count)
        destination=Path(destination).expanduser()
        if not destination.is_absolute() or destination.is_symlink() or '..' in destination.parts:
            raise ValueError('Choose an absolute local retrieval folder')
        destination.mkdir(parents=True,exist_ok=True,mode=0o700)
        directory=destination/('campaign-'+campaign_id[:16]+'-'+uuid.uuid4().hex[:12]);directory.mkdir(mode=0o700)
        partial=directory/'campaign.tar.gz.partial';p=self.profile
        args=['env','PYTHONDONTWRITEBYTECODE=1','PYTHONPATH='+p['remote_module_root'],p['remote_python'],
              '-m','cameo_glue_bridge.remote','--policy',p['remote_policy'],'export','--campaign',campaign_id,'--max-bytes',str(max_bytes)]
        args+=['--case-start',str(case_start)]
        if case_count is not None:args+=['--case-count',str(case_count)]
        received=0;last=0;child=None;timer=None
        try:
            with tempfile.TemporaryFile() as errors,partial.open('xb') as output:
                os.chmod(partial,0o600)
                child=self.popen(self.args()+[p['host'],shlex.join(args)],stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE,stderr=errors,env=self.local_environment())
                timer=threading.Timer(3600,child.kill);timer.daemon=True;timer.start()
                while True:
                    chunk=child.stdout.read(1024*1024)
                    if not chunk:break
                    received+=len(chunk)
                    if received>max_bytes+MAX_MANIFEST_BYTES+32*1024**2:raise ValueError('Compressed transfer exceeds the selected byte limit')
                    output.write(chunk)
                    if progress and time.monotonic()-last>=.25:progress(received);last=time.monotonic()
                child.wait(timeout=30)
                if child.returncode:
                    errors.seek(0);raise RuntimeError('Cluster data retrieval failed: '+errors.read(2000).decode(errors='replace'))
            manifest=verify_download(partial,campaign_id,max_bytes,case_start=case_start,case_count=case_count)
            final=directory/'campaign.tar.gz';partial.rename(final)
            manifest_path=directory/'retrieval-manifest.json';atomic_json(manifest_path,manifest,immutable=True)
            result=dict(campaign_id=campaign_id,archive_path=str(final),manifest_path=str(manifest_path),
                archive_sha256=sha(final),received_bytes=received,uncompressed_bytes=manifest['uncompressed_bytes'],
                file_count=len(manifest['files']),case_count=manifest['case_count'],verified=True)
            result.update(total_case_count=manifest.get('total_case_count',manifest['case_count']),
                case_start=manifest.get('case_start',0),case_indices=manifest.get('case_indices',list(range(manifest['case_count']))))
            atomic_json(directory/'retrieval-receipt.json',result,immutable=True)
            if progress:progress(received)
            return result
        except BaseException:
            if child is not None and child.poll() is None:child.kill();child.wait()
            # Keep any partial download labelled as such; shared originals are untouched.
            raise
        finally:
            if timer is not None:timer.cancel()

    def stage_bundle(self,directory):
        """Stream declared files over verified SSH; the head checks all hashes."""
        directory=Path(directory);manifest=read_json(directory/'bundle-manifest.json')
        from .contracts import verify_seal,sha
        from .staging import relative_name
        verify_seal(manifest);p=self.profile
        args=['env','PYTHONDONTWRITEBYTECODE=1','PYTHONPATH='+p['remote_module_root'],p['remote_python'],
              '-m','cameo_glue_bridge.remote','--policy',p['remote_policy'],'stage']
        child=self.popen(self.args()+[p['host'],shlex.join(args)],stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=self.local_environment())
        try:
            with tarfile.open(fileobj=child.stdin,mode='w|')as stream:
                stream.add(directory/'bundle-manifest.json',arcname='bundle-manifest.json',recursive=False)
                for name,record in sorted(manifest['files'].items()):
                    path=directory/relative_name(name)
                    if path.is_symlink()or not path.is_file()or sha(path)!=record['sha256']:
                        raise ValueError('Local prepared input changed: '+name)
                    stream.add(path,arcname=name,recursive=False)
            child.stdin.close();child.stdin=None
            stdout,stderr=child.communicate(timeout=600)
            if child.returncode:raise RuntimeError('Input staging failed: '+stderr.decode(errors='replace')[:1000])
            receipt=json.loads(stdout)
            if not receipt.get('verified')or receipt['bundle_identity']!=manifest['identity']or receipt['manifest_sha256']!=sha(directory/'bundle-manifest.json'):
                raise ValueError('Remote input staging did not verify the prepared bundle')
            return receipt
        except BaseException:
            if child.poll()is None:child.kill();child.wait()
            raise
