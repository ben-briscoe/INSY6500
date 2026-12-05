"""Streaming, hash-verified compressed copies of completed shared archives."""
import hashlib
import gzip
import io
import json
from pathlib import Path
import tarfile

from .contracts import canonical,digest,identity,read_json,sealed,sha,under_root,verify_seal
from .staging import relative_name

MAX_FILES=1000000
MAX_MANIFEST_BYTES=128*1024**2
DEFAULT_PACKAGE_CASES=500


def validate_case_request(case_start=0,case_count=None):
    if type(case_start) is not int or case_start<0:
        raise ValueError('First case index must be a nonnegative integer')
    if case_count is not None and (type(case_count) is not int or case_count<1):
        raise ValueError('Case count must be a positive integer')
    return case_start,case_count


def selected_cases(total,case_start=0,case_count=None):
    validate_case_request(case_start,case_count)
    if type(total) is not int or total<1 or case_start>=total:
        raise ValueError('Requested case range lies outside the campaign')
    count=min(DEFAULT_PACKAGE_CASES,total-case_start) if case_count is None else case_count
    if count>total-case_start:raise ValueError('Requested case range lies outside the campaign')
    return list(range(case_start,case_start+count))


def export_plan(catalog,campaign_id,max_bytes,*,case_start=0,case_count=None):
    """Read only: verified complete cases plus each common package once."""
    campaign,policy=catalog.read_campaign(campaign_id)
    status=catalog.status(campaign_id)
    if not status['complete'] or any(c['status']!='verified-complete' for c in status['cases']):
        raise ValueError('Data retrieval requires every campaign case to have a verified complete archive')
    if campaign.get('execution') and not status['retrievable']:
        raise ValueError('Wait for the dispatcher to finish cancelling surplus pending allocations before retrieval')
    indices=selected_cases(len(campaign['jobs']),case_start,case_count)
    files={};sources={};total=0
    def add(name,path,*,verified_record=None):
        nonlocal total
        relative_name(name);path=Path(path)
        if path.is_symlink() or not path.is_file():raise ValueError('Cannot retrieve redirected or missing archive file')
        if name in files:return
        size=path.stat().st_size;total+=size
        if total>max_bytes:raise ValueError('Campaign exceeds the selected retrieval byte limit')
        if len(files)>=MAX_FILES:raise ValueError('Campaign retrieval file count exceeds its limit')
        if verified_record is not None and size!=verified_record['bytes']:
            raise ValueError('Verified common archive size changed during retrieval preparation')
        files[name]=dict(bytes=size,sha256=verified_record['sha256'] if verified_record is not None else sha(path));sources[name]=path
    directory=catalog.directory(campaign_id)
    for name in ('campaign.json','deployment.json','summary.json','submissions.json'):
        add('campaign/'+name,directory/name)
    if campaign.get('execution'):
        for name in ('dispatch/submissions.json', 'dispatcher.json'):
            add('campaign/'+name, directory/name)
    common_seen=set()
    # Local to this export only. Every new export rehashes common inputs; case
    # receipts and payloads remain independently verified for every case.
    common_verifications={}
    for index in indices:
        case,job=status['cases'][index],campaign['jobs'][index]
        if case['index']!=index:raise ValueError('Campaign case indices differ from the requested range')
        if job['request'].get('schema')!='glue-layout-worker-request-v1':
            raise ValueError('Compressed retrieval requires a generic-layout archive; legacy campaign data remain on shared storage')
        archive=under_root(case['archive'],policy['archive_root'])
        from .layout_worker import verify_archive
        request = job['request']
        if request.get('backend') == 'auto':
            from .execution import verify_resolved_request
            resolved = read_json(archive/'request.json')
            verify_resolved_request(request, resolved, campaign['execution']['pools'])
            if case.get('request_identity') != identity(resolved):
                raise ValueError('Claimed resolved request differs from the native archive')
            receipt=verify_archive(archive,identity(resolved),common_verifications=common_verifications)
        else:
            receipt=verify_archive(archive,identity(request),common_verifications=common_verifications)
        if receipt['execution_status']!='complete':raise ValueError('Case archive is not complete')
        add('campaign/cases/'+str(case['index'])+'.json',directory/'cases'/(str(case['index'])+'.json'))
        for path in sorted(archive.rglob('*')):
            if path.is_symlink():raise ValueError('Archive contains a symlink')
            if path.is_file():add('cases/'+str(case['index'])+'/'+path.relative_to(archive).as_posix(),path)
        common=under_root(receipt['common_archive'],policy['archive_root'])
        if common not in common_seen:
            common_seen.add(common)
            key=(str(common.resolve()),receipt['bundle_manifest_sha256'],receipt['bundle_identity'])
            manifest=common_verifications[key]
            # These bytes were hashed in this operation by verify_archive.
            # Reuse that proof when recording the transfer manifest, avoiding
            # another full read of the same immutable shared assets.
            add('common/'+common.name+'/bundle-manifest.json',common/'bundle-manifest.json',
                verified_record=dict(bytes=(common/'bundle-manifest.json').stat().st_size,sha256=receipt['bundle_manifest_sha256']))
            for name,record in manifest['files'].items():
                add('common/'+common.name+'/'+name,common/relative_name(name),verified_record=record)
    manifest=sealed(dict(schema='glue-campaign-retrieval-v2',campaign_id=digest(campaign_id),
        case_count=len(indices),total_case_count=len(campaign['jobs']),case_start=indices[0],case_indices=indices,
        uncompressed_bytes=total,files=files))
    if len(canonical(manifest).encode())>MAX_MANIFEST_BYTES:raise ValueError('Retrieval manifest exceeds its limit')
    return manifest,sources


def stream_export(catalog,campaign_id,max_bytes,stream,*,case_start=0,case_count=None):
    manifest,sources=export_plan(catalog,campaign_id,max_bytes,case_start=case_start,case_count=case_count)
    with gzip.GzipFile(fileobj=stream,mode='wb',compresslevel=1,mtime=0) as compressed:
        with tarfile.open(fileobj=compressed,mode='w|') as archive:
            wire=canonical(manifest).encode();header=tarfile.TarInfo('retrieval-manifest.json');header.size=len(wire);header.mode=0o600
            archive.addfile(header,io.BytesIO(wire))
            for name,record in manifest['files'].items():
                file=sources[name]
                if file.stat().st_size!=record['bytes']:raise ValueError('Archive changed during retrieval')
                header=tarfile.TarInfo(name);header.size=record['bytes'];header.mode=0o600
                with file.open('rb') as source:archive.addfile(header,source)


def verify_download(path,campaign_id,max_bytes,*,case_start=0,case_count=None):
    """Verify without extracting or buffering data payloads in memory."""
    with tarfile.open(path,mode='r|gz') as archive:
        first=archive.next()
        if first is None or first.name!='retrieval-manifest.json' or not first.isfile() or first.size>MAX_MANIFEST_BYTES:
            raise ValueError('Compressed data has no bounded retrieval manifest')
        manifest=verify_seal(json.loads(archive.extractfile(first).read()))
        if manifest.get('schema') not in ('glue-campaign-retrieval-v1','glue-campaign-retrieval-v2') or manifest.get('campaign_id')!=digest(campaign_id):
            raise ValueError('Retrieved data belongs to another campaign')
        validate_case_request(case_start,case_count)
        if manifest['schema']=='glue-campaign-retrieval-v2':
            expected=selected_cases(manifest.get('total_case_count'),case_start,case_count)
            actual=manifest.get('case_indices')
            if (not isinstance(actual,list) or any(type(v) is not int for v in actual) or actual!=expected
                    or type(manifest.get('case_start')) is not int or manifest['case_start']!=expected[0]
                    or type(manifest.get('case_count')) is not int or manifest['case_count']!=len(expected)):
                raise ValueError('Retrieved case range differs from the requested indices')
        else:
            # Existing small whole-campaign downloads remain readable. Legacy
            # archives cannot satisfy an explicitly requested partial range.
            if case_start!=0 or case_count is not None or type(manifest.get('case_count')) is not int or not 1<=manifest['case_count']<=DEFAULT_PACKAGE_CASES:
                raise ValueError('Legacy archive does not identify the requested case range')
            expected=list(range(manifest['case_count']))
        files=manifest['files']
        if not isinstance(files,dict) or len(files)>MAX_FILES:raise ValueError('Retrieval manifest file count exceeds its limit')
        total=0;seen=set();campaign_record=None
        for name,record in files.items():
            relative_name(name);digest(record['sha256'])
            if type(record['bytes']) is not int or record['bytes']<0:raise ValueError('Invalid retrieval file size')
            total+=record['bytes']
        if total!=manifest['uncompressed_bytes'] or total>max_bytes:raise ValueError('Retrieval exceeds the selected byte limit')
        while (member:=archive.next()) is not None:
            name=member.name;relative_name(name)
            if not member.isfile() or name not in files or name in seen or member.size!=files[name]['bytes']:
                raise ValueError('Unexpected, duplicate or unsafe compressed member')
            checksum=hashlib.sha256();source=archive.extractfile(member)
            metadata=bytearray() if name=='campaign/campaign.json' else None
            if metadata is not None and member.size>128*1024**2:
                raise ValueError('Retrieved campaign metadata exceeds its existing size limit')
            while True:
                chunk=source.read(1024*1024)
                if not chunk:break
                checksum.update(chunk)
                if metadata is not None:metadata.extend(chunk)
            if checksum.hexdigest()!=files[name]['sha256']:raise ValueError('Retrieved file checksum differs: '+name)
            if metadata is not None:campaign_record=verify_seal(json.loads(metadata))
            seen.add(name)
        if seen!=set(files):raise ValueError('Retrieved file inventory is incomplete')
        # Verify that the files actually contain exactly the selected global
        # case directories and their catalog records, not only a claimed count.
        case_paths=set();catalog_paths=set()
        for name in files:
            parts=name.split('/')
            if parts[0]=='cases':
                if len(parts)<3 or not parts[1].isdecimal() or str(int(parts[1]))!=parts[1]:
                    raise ValueError('Invalid retrieved global case index')
                case_paths.add(int(parts[1]))
            elif len(parts)==3 and parts[:2]==['campaign','cases']:
                if not parts[2].endswith('.json') or not parts[2][:-5].isdecimal() or str(int(parts[2][:-5]))!=parts[2][:-5]:
                    raise ValueError('Invalid retrieved case catalog index')
                catalog_paths.add(int(parts[2][:-5]))
        if case_paths!=set(expected) or catalog_paths!=set(expected):
            raise ValueError('Retrieved case files are missing or outside the requested range')
        if (not campaign_record or campaign_record['identity']!=campaign_id
                or len(campaign_record['jobs'])!=manifest.get('total_case_count',manifest['case_count'])):
            raise ValueError('Retrieved total case count differs from the sealed campaign')
    return manifest
