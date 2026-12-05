"""Loopback-only detachable campaign console; no password collection endpoint."""
import hashlib
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import threading
import urllib.parse
import urllib.request

from .contracts import atomic_json, canonical, digest, exclusive_lock, identity, read_json, safe_name
from .transport import SshClient
from .worker_sources import validate_profile_campaign


from . import console_ui


_READ_OPERATIONS = ('health', 'status', 'connection', 'campaigns', 'campaign-groups',
                    'study', 'generic-current', 'catalog', 'retrievals')


def local_path(value):
    """Accept an ordinary local Windows drive path without invoking a shell."""
    if not isinstance(value,str):raise ValueError('Expected a local file path')
    if re.match(r'^[A-Za-z]:[\\/]',value):value='/mnt/'+value[0].lower()+'/'+value[3:].replace('\\','/')
    return Path(value).expanduser()


class Console:
    def __init__(self,profile,state_directory,*,client=None):
        self.profile=profile;self.state_directory=Path(state_directory);self.client=client or SshClient(profile)
        self.token=secrets.token_urlsafe(32);self.nonce=secrets.token_urlsafe(20)
        self.state_directory.mkdir(parents=True,exist_ok=True,mode=0o700)
        if self.state_directory.is_symlink(): raise ValueError('Console state cannot be a symlink')
        if os.name=='posix' and self.state_directory.stat().st_mode & 0o077:
            raise ValueError('Console state directory must be private (mode0700)')
        for file in (self.state_directory/'retrievals').glob('*.json'):
            record=read_json(file)
            if record.get('status')=='running':
                record.update(status='failed',error='Local download stopped before verification. Retry retrieval; cluster data are unchanged.')
                atomic_json(file,record)

    @staticmethod
    def _group_definition(value):
        """Validate presentation metadata, independently of sealed run inputs."""
        if not isinstance(value, dict) or value.get('schema', 'cameo-glue-campaign-group-v1') != 'cameo-glue-campaign-group-v1':
            raise ValueError('Expected campaign group metadata')
        label = value.get('label')
        if not isinstance(label, str) or not label.strip() or len(label) > 200 or any(ord(c) < 32 for c in label):
            raise ValueError('Campaign group needs a short descriptive label')
        members = value.get('campaign_ids')
        if not isinstance(members, list) or not 1 <= len(members) <= 10000:
            raise ValueError('Campaign group needs a bounded list of campaign IDs')
        members = [digest(member) for member in members]
        if len(members) != len(set(members)):
            raise ValueError('Campaign group members must be distinct')
        members = sorted(members)
        labels = value.get('member_labels', {})
        if (not isinstance(labels, dict) or not set(labels) <= set(members)
                or any(not isinstance(text, str) or not text.strip() or len(text) > 200
                       or any(ord(c) < 32 for c in text) for text in labels.values())):
            raise ValueError('Member labels must describe members of this campaign group')
        layouts = value.get('member_layouts', {})
        if not isinstance(layouts, dict) or not set(layouts) <= set(members):
            raise ValueError('Layout metadata must describe members of this campaign group')
        normalized = {}
        for campaign_id, entries in layouts.items():
            if not isinstance(entries, list) or not 1 <= len(entries) <= 1000:
                raise ValueError('Campaign layout metadata needs a bounded list of layouts')
            identifiers, assigned, descriptions = set(), set(), []
            for entry in entries:
                if not isinstance(entry, dict):
                    raise ValueError('Invalid campaign layout descriptor')
                layout_id = safe_name(entry.get('layout_id'), 'layout ID')
                text, indices = entry.get('label'), entry.get('case_indices')
                if (layout_id in identifiers or not isinstance(text, str) or not text.strip()
                        or len(text) > 200 or any(ord(c) < 32 for c in text)):
                    raise ValueError('Campaign layouts need distinct IDs and descriptive labels')
                if (not isinstance(indices, list) or not 1 <= len(indices) <= 100000
                        or any(type(index) is not int or not 0 <= index < 1000000 for index in indices)
                        or len(indices) != len(set(indices)) or assigned & set(indices)):
                    raise ValueError('Each simulation index may belong to only one campaign layout')
                identifiers.add(layout_id); assigned.update(indices)
                descriptions.append(dict(layout_id=layout_id, label=text.strip(), case_indices=sorted(indices)))
            normalized[campaign_id] = descriptions
        group_id = digest(value['group_id']) if value.get('group_id') is not None else identity(
            dict(schema='cameo-glue-campaign-group-v1', campaign_ids=members))
        return dict(schema='cameo-glue-campaign-group-v1', group_id=group_id,
                    label=label.strip(), campaign_ids=members,
                    **(dict(member_labels={key: text.strip() for key, text in labels.items()}) if labels else {}),
                    **(dict(member_layouts=normalized) if normalized else {}))

    def campaign_groups(self):
        """Local campaign navigation survives Cameo and console restarts."""
        directory = self.state_directory/'campaign-groups'
        if directory.is_symlink():
            raise ValueError('Campaign group storage cannot be a symlink')
        groups = []
        for path in sorted(directory.glob('*.json')):
            if path.is_symlink() or not re.fullmatch('[0-9a-f]{64}\\.json', path.name):
                raise ValueError('Invalid stored campaign group file')
            stored = read_json(path)
            record = self._group_definition(stored)
            if record['group_id'] != path.stem:
                raise ValueError('Stored campaign group identity differs')
            registered = stored.get('registered_utc')
            if not isinstance(registered, str) or datetime.fromisoformat(registered).tzinfo is None:
                raise ValueError('Stored campaign group registration time is invalid')
            groups.append(dict(record, registered_utc=registered))
        return groups

    def register_campaign_group(self, value):
        definition = self._group_definition(value)
        directory = self.state_directory/'campaign-groups'
        if directory.is_symlink():
            raise ValueError('Campaign group storage cannot be a symlink')
        directory.mkdir(exist_ok=True, mode=0o700)
        with exclusive_lock(directory/'.groups.lock'):
            existing = self.campaign_groups()
            for group in existing:
                if group['group_id'] != definition['group_id'] and set(group['campaign_ids']) & set(definition['campaign_ids']):
                    raise ValueError('A campaign already belongs to another campaign group')
            previous = next((group for group in existing if group['group_id'] == definition['group_id']), None)
            record = dict(definition, registered_utc=previous['registered_utc'] if previous else datetime.now(timezone.utc).isoformat())
            for key in ('member_labels', 'member_layouts'):
                kept = {member: description for member, description in (previous or {}).get(key, {}).items()
                        if member in record['campaign_ids']}
                kept.update(record.get(key, {}))
                if kept:
                    record[key] = kept
            atomic_json(directory/(record['group_id']+'.json'), record)
        return record

    def _campaign_layouts(self, campaign):
        """Full job membership is static metadata, never inferred live progress."""
        labels = {}
        try:
            catalog = self.catalog()
            if catalog.get('definition', {}).get('model', {}).get('source_sha256') == campaign['model']['source_sha256']:
                labels = {entry['layout_id']: entry['label'] for entry in catalog['layouts']
                          if entry.get('verified') and entry.get('layout_id') and entry.get('label')}
        except (OSError, KeyError, ValueError):
            # A previously prepared campaign can still register if its optional
            # local display catalog has moved. Its declared IDs remain exact.
            pass
        descriptions = {}
        for index, job in enumerate(campaign['jobs']):
            layout_id = job.get('layout_id')
            if not layout_id:
                # Legacy modes need an explicit matching catalog declaration;
                # arbitrary mode names are not silently treated as layouts.
                layout_id = job.get('mode')
                if layout_id not in labels:
                    continue
            description = descriptions.setdefault(layout_id, dict(layout_id=layout_id,
                label=labels.get(layout_id, layout_id), case_indices=[]))
            description['case_indices'].append(index)
        return list(descriptions.values())

    def _status_with_layouts(self, status):
        campaign_id = status.get('campaign_id')
        entries = next((group.get('member_layouts', {}).get(campaign_id, [])
                        for group in self.campaign_groups() if campaign_id in group['campaign_ids']), [])
        if not entries or not isinstance(status.get('cases'), list):
            return status
        by_index = {index: entry for entry in entries for index in entry['case_indices']}
        cases = []
        for case in status['cases']:
            record = dict(case)
            index = record.get('index')
            descriptor = by_index.get(index) if type(index) is int else None
            if descriptor:
                if not record.get('layout_id'):
                    record['layout_id'] = descriptor['layout_id']
                if record['layout_id'] == descriptor['layout_id'] and not record.get('layout_label'):
                    record['layout_label'] = descriptor['label']
            cases.append(record)
        return dict(status, cases=cases)

    def _campaign_group_for_request(self, campaign_id, payload, model=None):
        """An ordinary submission gets a parent; batch authors may declare one."""
        campaign_id = digest(campaign_id)
        requested = payload.get('campaign_group')
        groups = self.campaign_groups()
        if requested is not None:
            if isinstance(requested, str):
                group = next((group for group in groups if group['group_id'] == digest(requested)), None)
                if group is None:
                    raise ValueError('Unknown campaign group')
            else:
                group = self._group_definition(requested)
            if campaign_id not in group['campaign_ids']:
                raise ValueError('Submitted campaign is absent from its campaign group')
            # Reject an ambiguous parent before registering/submitting remotely.
            if any(other['group_id'] != group['group_id'] and set(group['campaign_ids']) & set(other['campaign_ids']) for other in groups):
                raise ValueError('A campaign already belongs to another campaign group')
            return group
        existing = next((group for group in groups if campaign_id in group['campaign_ids']), None)
        if existing:
            return existing
        label = payload.get('campaign_label')
        if label is None:
            current = self.state_directory/'current-layout-study.json'
            if current.exists():
                path = Path(read_json(current)['path'])
                if path.is_file() and not path.is_symlink():
                    study = read_json(path)
                    label = study.get('label') or study.get('study_id')
        if label is None:
            label = (model or {}).get('element', 'Campaign').rsplit('::', 1)[-1].strip("'")
        return self._group_definition(dict(label=label, campaign_ids=[campaign_id]))

    def remember_layout(self, path, definition):
        current=self.state_directory/'current-layout-study.json'
        record=read_json(current) if current.exists() else {}
        known=record.get('available_layouts',[]) if record.get('path')==str(path) else []
        available={item['path']:item for item in known}
        available.update({item['path']:item for item in definition['layouts']})
        atomic_json(current,dict(path=str(path),available_layouts=list(available.values())))

    def catalog(self):
        from .layout import load_layout,package_file
        from .layout_sampling import validate_definition
        from .contracts import sha
        current=self.state_directory/'current-layout-study.json'
        runtime=self.profile.get('layout_runtime',{})
        result=dict(loaded=False,layouts=[],sampling_methods=['lhs','random','grid','explicit'],
            suggested_download_directory=str(Path.home()/'Downloads'/'GlueStudies'),
            runtime=dict(backend=runtime.get('backend'),resources=runtime.get('resources',{}),caps=runtime.get('caps',{}),
                pools=runtime.get('pools',[]),dispatcher=runtime.get('dispatcher',{}),
                gpu_scheduler_verified=self.profile['deployment'].get('gpu_scheduler_verified',False)))
        if not current.exists():return result
        record=read_json(current);path=Path(record['path'])
        if len(path.parts)>5 and path.parts[1:4]==('mnt','c','Users'):
            result['suggested_download_directory']='C:\\Users\\'+path.parts[4]+'\\Downloads\\GlueStudies'
        definition=validate_definition(read_json(path))
        selected={v['path'] for v in definition['layouts']}
        available={v['path']:v for v in record.get('available_layouts',definition['layouts'])}
        available.update({v['path']:v for v in definition['layouts']})
        for reference in available.values():
            entry=dict(path=reference['path'],sha256=reference['sha256'],selected=reference['path'] in selected,verified=False)
            try:
                file=package_file(path.parent,reference['path'])
                if sha(file)!=reference['sha256']:raise ValueError('Layout manifest checksum differs')
                declared=read_json(file)
                if isinstance(declared.get('layout_id'),str):entry['layout_id']=declared['layout_id']
                layout=load_layout(file);qualification=layout.get('qualification',{})
                declaration=qualification if isinstance(qualification,dict) else dict(status=str(qualification))
                states=[str(declaration.get('status','')).lower()]
                resources=[]
                for asset in layout.get('assets',[]):
                    resource={key:asset[key] for key in ('id','path','sha256','version')}
                    resource.update(kind=asset.get('kind','json'),package_path=(Path(reference['path']).parent/asset['path']).as_posix(),
                        bindings=[dict(binding) for binding in asset.get('bindings',[])])
                    if asset.get('kind','json')=='json':
                        payload=read_json(package_file(file.parent,asset['path']))
                        value=payload.get('qualification') if isinstance(payload,dict) else None
                        if value is not None:states.append(str(value.get('status','') if isinstance(value,dict) else value).lower())
                        if isinstance(payload,dict):
                            for key in ('schema','unit_id','qualification'):
                                if key in payload:resource[key]=payload[key]
                    resources.append(resource)
                mechanics=any('mechanics' in value or 'fixture' in value for value in states)
                explicitly_unqualified=any(value in ('unqualified','pending','unvalidated','mechanics-only') for value in states)
                ready=declaration.get('research_ready') is True and states[0] in ('qualified','ready','research-ready') and not mechanics and not explicitly_unqualified
                state='mechanics-fixture' if mechanics else ('qualified' if ready else 'unqualified')
                notes=['Package files and bindings are hash-verified. Qualification is declared by the package, not measured by the console.']
                if declaration.get('note'):notes.append(str(declaration['note']))
                if not ready:notes.append('Suitable for configuration review; research acquisition requires qualified resources.')
                entry.update(layout_id=layout['layout_id'],label=layout.get('label') or layout['sysml_root'].rsplit('::',1)[-1].strip("'"),
                    sysml_root=layout['sysml_root'],verified=True,asset_count=len(layout.get('assets',[])),qualification=qualification,
                    template=dict(layout['template'],package_path=(Path(reference['path']).parent/layout['template']['path']).as_posix()),
                    resources=resources,targets=[dict(id=key,**{name:target[name] for name in ('value_type','unit','selector','attribute') if name in target})
                        for key,target in sorted(layout.get('targets',{}).items())],
                    readiness=dict(state=state,research_ready=ready,notes=notes))
                if layout.get('parameter_preparation'):
                    entry['parameter_preparation']=dict(layout['parameter_preparation'],
                        local_only=True,profile_admitted=any(item.get('id')==layout['parameter_preparation']['adapter']
                            for item in self.profile.get('local_preparers',[])))
            except Exception as error:
                entry.update(label=reference['path'],readiness=dict(state='unqualified',research_ready=False,notes=[str(error)[:1000]]),error=str(error)[:1000])
            result['layouts'].append(entry)
        result.update(loaded=True,path=str(path),definition=definition)
        return result

    def retrievals(self):
        directory=self.state_directory/'retrievals'
        return dict(transfers=[read_json(p) for p in sorted(directory.glob('*.json'))] if directory.exists() else [])

    def retrieve(self,payload):
        from .contracts import digest,positive_int
        from .retrieval import validate_case_request
        campaign_id=digest(payload['campaign_id'])
        destination=local_path(payload['destination'])
        if not destination.is_absolute() or destination.is_symlink() or '..' in destination.parts:
            raise ValueError('Choose an absolute local destination without parent traversal')
        maximum=positive_int(payload.get('max_bytes',10*1024**3),'retrieval byte limit',1024**4)
        start,count=validate_case_request(payload.get('case_start',0),payload.get('case_count'))
        transfer_id=secrets.token_hex(16);directory=self.state_directory/'retrievals';directory.mkdir(exist_ok=True,mode=0o700)
        record=dict(transfer_id=transfer_id,campaign_id=campaign_id,status='running',destination=str(destination),received_bytes=0,max_bytes=maximum,
            case_start=start,case_count=count)
        file=directory/(transfer_id+'.json');atomic_json(file,record)
        def run():
            try:
                def progress(received):
                    record['received_bytes']=received;atomic_json(file,record)
                selection=dict(case_start=start,case_count=count) if start or count is not None else {}
                result=self.client.retrieve(campaign_id,destination,max_bytes=maximum,progress=progress,**selection)
                record.update(result,status='complete')
            except Exception as error:record.update(status='failed',error=type(error).__name__+': '+str(error)[:1500])
            finally:atomic_json(file,record)
        threading.Thread(target=run,name='glue-retrieval-'+transfer_id,daemon=True).start()
        return dict(transfer_id=transfer_id,status='running')

    def operation(self,name,payload):
        if name=='health': return dict(service='cameo-glue-console-v1',profile_id=identity(self.profile))
        if name=='connection':
            selected=getattr(self.client,'profile',self.profile)
            return dict(connected=self.client.connected(),host=selected['host'],user=selected['user'],
                        configured_user=self.profile['user'])
        if name=='connect':
            if not isinstance(payload,dict) or set(payload)-{'user'}:
                raise ValueError('Login accepts an SSH username only; enter the password in the local SSH terminal')
            return self.client.open_login_terminal(user=payload['user']) if 'user'in payload else self.client.open_login_terminal()
        if name=='disconnect': return self.client.disconnect()
        if name=='catalog':return self.catalog()
        if name=='retrievals':return self.retrievals()
        if name=='retrieve':return self.retrieve(payload)
        if name=='campaign-groups':return dict(groups=self.campaign_groups())
        if name=='campaign-group-register':return self.register_campaign_group(payload)
        if name.startswith('generic-'):
            from .layout_sampling import validate_definition,sample_study
            if name=='generic-current':
                current=self.state_directory/'current-layout-study.json'
                if not current.exists():return dict(loaded=False)
                path=Path(read_json(current)['path'])
                return dict(loaded=True,path=str(path),definition=validate_definition(read_json(path)))
            path=local_path(payload['path'])
            if not path.is_absolute() or path.suffix.lower()!='.json' or path.is_symlink():
                raise ValueError('Choose an absolute local JSON study path')
            if name=='generic-load':
                definition=validate_definition(read_json(path))
                self.remember_layout(path,definition)
                return dict(path=str(path),definition=definition)
            if name in ('generic-save','generic-validate','generic-preview'):
                definition=validate_definition(payload['definition'])
                if name=='generic-save':
                    if path.exists() and read_json(path).get('schema')!='glue-study-v1':
                        raise ValueError('Refusing to replace a non-study JSON file')
                    atomic_json(path,definition)
                    self.remember_layout(path,definition)
                    return dict(status='saved',path=str(path))
                if name=='generic-validate':return dict(valid=True)
                plan=sample_study(path,definition=definition,maximum_cases=self.profile['deployment']['max_jobs'],
                                  local_preparers=self.profile.get('local_preparers'))
                return dict(native_cases=plan['native_cases'],physical_scenarios=plan['physical_scenarios'],
                            sampled_settings=plan['sampled_settings'],seed_version=plan['seed_version'],
                            table_sha256=identity(plan['rows']),first_rows=plan['rows'][:3],native_invocations=0)
            if name=='generic-prepare':
                from .layout_campaign import prepare
                destination=self.state_directory/'prepared-layouts'/identity(dict(study=read_json(path),deployment=self.profile['deployment']['identity'],runtime=self.profile.get('layout_runtime')))
                result=prepare(path,self.profile,destination)
                result['stage_receipt']=self.client.stage_bundle(result['input_directory'])
                atomic_json(destination/'stage-receipt.json',result['stage_receipt'])
                return result
            raise ValueError('Unknown layout study operation')
        if name=='campaigns':
            if self.profile.get('capabilities',{}).get('campaign_overview'):
                result=self.client.invoke('overview')
            else:
                result=self.client.invoke('list')
                for campaign in result['campaigns']:
                    try:
                        status=self.client.invoke('status',campaign_id=campaign['campaign_id'])
                        campaign.update(counts=status['counts'],total_cases=status['total_cases'],complete=status['complete'],
                            progress_percent=round(100*status['counts'].get('verified-complete',0)/max(1,status['total_cases']),1),
                            retrievable=status.get('retrievable',status['complete']),paused=status.get('paused'),cancel_requested=status.get('cancel_requested',False))
                    except Exception as error:campaign.update(status_error=str(error)[:1000],retrievable=False,complete=False,
                        counts={},total_cases=campaign.get('native_cases',0),progress_percent=None)
            result['groups']=self.campaign_groups()
            return result
        if name in ('study','sample-current','prepare-current'):
            current=self.state_directory/'current-study.json'
            if not current.exists():
                if name=='study':return dict(loaded=False)
                raise ValueError('Choose an exported SysML study through the Cameo plugin first')
            record=read_json(current)
            from .contracts import under_root,sha
            path=under_root(self.state_directory/record['model_relative'],self.state_directory)
            definition=record['definition']
            if sha(path)!=definition['model']['source_sha256']:raise ValueError('Selected model snapshot changed')
            if name=='study':return dict(loaded=True,element=definition['model']['element'],model_sha256=sha(path))
            if name=='sample-current':return self.operation('sample',dict(definition=definition,model_text=path.read_text()))
            if 'compiler'not in self.profile:raise ValueError('This connection profile has no admitted physical-bench mapping')
            from .compiler import compile_campaign
            destination=self.state_directory/'prepared'/identity(dict(model=definition['model'],mapping=self.profile['compiler']['identity'],deployment=self.profile['deployment']['identity']))
            result=compile_campaign(definition,path,self.profile['compiler'],self.profile['deployment'],destination)
            result['stage_receipt']=self.client.stage_bundle(result['input_directory'])
            atomic_json(destination/'stage-receipt.json',result['stage_receipt'])
            return result
        if name=='sample':
            from .sampling import sample
            source=payload['model_text'].encode()
            if len(source)>8*1024*1024: raise ValueError('SysML model snapshot exceeds 8 MiB')
            digest=hashlib.sha256(source).hexdigest();path=self.state_directory/'models'/(digest+'.sysml')
            path.parent.mkdir(exist_ok=True,mode=0o700)
            if not path.exists():
                fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                with os.fdopen(fd,'wb') as stream: stream.write(source)
            modes=payload['definition']['study']['correctionModes']
            from .sampling import mapping_identity_version
            sampling_version=mapping_identity_version(self.profile.get('compiler',{}))
            result=sample(payload['definition'],path,maximum_trials=self.profile['deployment']['max_jobs']//max(1,len(modes)),
                          identity_version=sampling_version)
            atomic_json(self.state_directory/'designs'/(result['design_id']+'.json'),result,immutable=True)
            return result
        if name in ('register','preview'):
            campaign=validate_profile_campaign(payload['campaign'],self.profile)
            if name=='preview':
                r=campaign['resources']
                return dict(campaign_id=campaign['identity'],native_cases=len(campaign['jobs']),parallel_jobs=r['max_concurrent_jobs'],
                    time_limit_s=r['time_limit_s'],output_cap_bytes=max(j['request']['caps']['max_output_bytes'] for j in campaign['jobs']),
                    maximum_total_output_bytes=sum(j['request']['caps']['max_output_bytes'] for j in campaign['jobs']),model=campaign['model'],native_invocations=0)
            group=self._campaign_group_for_request(campaign['identity'],payload,campaign['model'])
            layouts=self._campaign_layouts(campaign)
            if layouts:
                group=dict(group, member_layouts={**group.get('member_layouts', {}), campaign['identity']:layouts})
            result=self.client.invoke('register',campaign=campaign)
            return dict(result,campaign_group=self.register_campaign_group(group))
        if name=='submit':
            group=self._campaign_group_for_request(payload['campaign_id'],payload)
            result=self.client.invoke(name,campaign_id=payload['campaign_id'])
            return dict(result,campaign_group=self.register_campaign_group(group))
        if name=='status':return self._status_with_layouts(self.client.invoke(name,campaign_id=payload['campaign_id']))
        if name=='cancel': return self.client.invoke(name,campaign_id=payload['campaign_id'])
        raise ValueError('Unknown console operation')

    def handler(self):
        console=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass  # No tokens, payloads or SSH data in access logs.

            def send(self,code,value,content_type='application/json'):
                raw=(json.dumps(value,allow_nan=False).encode() if content_type=='application/json' else value if isinstance(value,bytes) else value.encode())
                self.send_response(code);self.send_header('Content-Type',content_type+'; charset=utf-8')
                self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store')
                self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer')
                self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'nonce-"+console.nonce+"'; style-src 'self' 'nonce-"+console.nonce+"'; frame-ancestors 'none'; base-uri 'none'")
                self.end_headers();self.wfile.write(raw)

            def handle_request(self):
                origin='http://127.0.0.1:'+str(self.server.server_port)
                if self.headers.get('Host')!='127.0.0.1:'+str(self.server.server_port):
                    self.send(403,dict(error='Unexpected loopback Host'));return
                parsed=urllib.parse.urlsplit(self.path)
                if self.command=='GET' and parsed.path=='/':
                    self.send(200,console_ui.render_html(console.nonce),'text/html');return
                if self.command=='GET' and parsed.path.startswith('/assets/'):
                    name=parsed.path.removeprefix('/assets/')
                    asset=console_ui.load_asset(name) if re.fullmatch(r'[a-z][a-z0-9_-]*\.(?:js|css)',name) else None
                    if asset is None:self.send(404,dict(error='Unknown public asset'))
                    else:self.send(200,asset[0],asset[1])
                    return
                if not parsed.path.startswith('/api/'):
                    self.send(404,dict(error='Unknown path'));return
                if not secrets.compare_digest(self.headers.get('Authorization',''),'Bearer '+console.token):
                    self.send(403,dict(error='Console session authentication required'));return
                try:
                    if self.command=='POST':
                        if self.headers.get('Origin')!=origin or self.headers.get('Content-Type','').split(';')[0]!='application/json':
                            raise ValueError('Same-origin JSON request required')
                        length=int(self.headers.get('Content-Length','0'))
                        if not 0<length<=128*1024*1024: raise ValueError('Invalid request length')
                        payload=json.loads(self.rfile.read(length))
                    else:
                        payload={k:v[-1] for k,v in urllib.parse.parse_qs(parsed.query).items()}
                    name=parsed.path.removeprefix('/api/')
                    if (self.command=='GET' and name not in _READ_OPERATIONS) or (self.command=='POST' and name in _READ_OPERATIONS):
                        raise ValueError('Operation requires a different HTTP method')
                    self.send(200,console.operation(name,payload))
                except Exception as error:
                    self.send(400,dict(error=type(error).__name__+': '+str(error)[:1500]))

            do_GET=handle_request
            do_POST=handle_request
        return Handler

    def serve(self,session_file,*,port=0):
        server=ThreadingHTTPServer(('127.0.0.1',port),self.handler())
        record=dict(schema='cameo-glue-console-session-v1',pid=os.getpid(),url='http://127.0.0.1:'+str(server.server_port)+'/',token=self.token,profile_id=identity(self.profile))
        stat=Path('/proc')/str(os.getpid())/'stat';boot=Path('/proc/sys/kernel/random/boot_id')
        if stat.exists():record['process_start_ticks']=stat.read_text().rsplit(')',1)[1].split()[19]
        if boot.exists():record['boot_id']=boot.read_text().strip()
        atomic_json(session_file,record)
        # Print the non-secret base only. The plugin reads the private session
        # record locally and places the token in the browser URL fragment.
        print(record['url'],flush=True)
        try: server.serve_forever(poll_interval=.5)
        finally: server.server_close()
