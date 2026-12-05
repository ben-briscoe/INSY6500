"""Bounded checksum-verified input staging; never modifies native output data."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import uuid

from .contracts import atomic_json,exclusive_lock,read_json,sha,under_root,validate_policy,verify_seal


def relative_name(name):
    p=Path(name)
    if not name or p.is_absolute() or '..'in p.parts or '\\'in name or '\x00'in name:
        raise ValueError('Unsafe staged input path')
    return p


def verify_staged(policy,record):
    root=under_root(record['path'],policy['request_root']);manifest_file=root/'bundle-manifest.json'
    if manifest_file.is_symlink()or sha(manifest_file)!=record['manifest_sha256']:
        raise ValueError('Staged input manifest is missing or changed')
    manifest=verify_seal(read_json(manifest_file))
    if manifest['identity']!=record['identity']or root.name!=manifest['identity']:
        raise ValueError('Staged input bundle identity differs')
    for name,description in manifest['files'].items():
        path=under_root(root/relative_name(name),root)
        if path.is_symlink()or not path.is_file()or path.stat().st_size!=description['bytes']or sha(path)!=description['sha256']:
            raise ValueError('Staged input content is missing or changed: '+name)
    return manifest


def stage(policy,stream=None):
    """Receive an uncompressed tar stream with a manifest as its first member."""
    validate_policy(policy);stream=stream or sys.stdin.buffer
    root=Path(policy['request_root']);root.mkdir(parents=True,exist_ok=True,mode=0o700)
    maximum=policy.get('max_input_bundle_bytes',2*1024**3)
    with tarfile.open(fileobj=stream,mode='r|')as archive:
        first=archive.next()
        if not first or first.name!='bundle-manifest.json' or not first.isreg() or not 0<first.size<=8*1024**2:
            raise ValueError('Staged inputs must begin with a bounded bundle manifest')
        wire=archive.extractfile(first).read();manifest=json.loads(wire);verify_seal(manifest)
        if manifest.get('schema')!='cameo-glue-input-bundle-v1':raise ValueError('Unsupported input bundle')
        files=manifest['files']
        if not isinstance(files,dict)or not files or len(files)>policy['max_jobs']*4+20:
            raise ValueError('Input bundle file count exceeds admitted limits')
        for name,record in files.items():
            relative_name(name)
            if name=='bundle-manifest.json' or type(record['bytes'])is not int or record['bytes']<0:
                raise ValueError('Invalid input inventory')
        if sum(x['bytes']for x in files.values())>maximum:raise ValueError('Input bundle exceeds deployment byte cap')
        destination=under_root(root/manifest['identity'],root)
        with exclusive_lock(root/('.'+manifest['identity']+'.lock')):
            temporary=under_root(root/('.staging-'+uuid.uuid4().hex),root);temporary.mkdir(mode=0o700)
            try:
                seen=set()
                while (entry:=archive.next())is not None:
                    name=entry.name
                    if name not in files or name in seen or not entry.isreg()or entry.size!=files[name]['bytes']:
                        raise ValueError('Unexpected, duplicate or nonregular input bundle member')
                    seen.add(name);path=temporary/relative_name(name);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
                    h=hashlib.sha256();source=archive.extractfile(entry)
                    with path.open('xb')as output:
                        os.chmod(path,0o600)
                        while True:
                            block=source.read(1024**2)
                            if not block:break
                            output.write(block);h.update(block)
                    if h.hexdigest()!=files[name]['sha256']:raise ValueError('Staged file checksum differs: '+name)
                if seen!=set(files):raise ValueError('Input bundle is missing declared files')
                # Preserve the exact original manifest bytes, including its SHA.
                (temporary/'bundle-manifest.json').write_bytes(wire)
                os.chmod(temporary/'bundle-manifest.json',0o600)
                reused=False
                if destination.exists():
                    if destination.is_symlink()or (destination/'bundle-manifest.json').read_bytes()!=wire:
                        raise ValueError('Existing immutable input bundle differs')
                    for name,record in files.items():
                        path=under_root(destination/name,destination)
                        if path.is_symlink()or not path.is_file()or path.stat().st_size!=record['bytes']or sha(path)!=record['sha256']:
                            raise ValueError('Previously staged input changed: '+name)
                    reused=True
                else:os.replace(temporary,destination)
                return dict(schema='cameo-glue-input-stage-receipt-v1',bundle_identity=manifest['identity'],
                    manifest_sha256=hashlib.sha256(wire).hexdigest(),path=str(destination),
                    files=len(files),bytes=sum(x['bytes']for x in files.values()),verified=True,reused=reused)
            finally:
                if temporary.exists():shutil.rmtree(temporary)
