"""Completed native archives are copied as bounded verified compressed streams."""
from copy import deepcopy
from collections import Counter
import io
import json
from pathlib import Path
import shutil
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from cameo_glue_bridge.contracts import atomic_json,canonical,identity,read_json,sealed,sha
from cameo_glue_bridge.layout_campaign import prepare
from cameo_glue_bridge.layout_worker import run,verify_archive
from cameo_glue_bridge.remote import Catalog
from cameo_glue_bridge.retrieval import export_plan,stream_export,verify_download,selected_cases,validate_case_request
from cameo_glue_bridge.transport import SshClient
from test_layout_pipeline import fixture,NativeFixture


class Process:
    def __init__(self,wire):self.stdout=io.BytesIO(wire);self.returncode=0
    def wait(self,timeout=None):return self.returncode
    def poll(self):return self.returncode
    def kill(self):self.returncode=-9


class RetrievalTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.study,self.definition,self.profile=fixture(self.root)
        self.definition['sampling']=dict(method='explicit',seed='43',rows=[dict(weather=.1,adjustment=.2)])
        atomic_json(self.study,self.definition)
        result=prepare(self.study,self.profile,self.root/'prepared');self.campaign=result['campaign']
        shutil.copytree(result['input_directory'],self.campaign['input_bundle']['path'])
        self.catalog=Catalog(self.profile['deployment']);self.catalog.register(self.campaign)
        NativeFixture.write_final=True

    def tearDown(self):self.temp.cleanup()

    def complete(self):
        for index,job in enumerate(self.campaign['jobs']):
            result=run(job['request'],self.profile['deployment'],runner_factory=NativeFixture)
            atomic_json(self.catalog.directory(self.campaign['identity'])/'cases'/(str(index)+'.json'),
                dict(index=index,logical_id=job['logical_id'],status='verified-complete',archive=result['archive']))

    def test_only_complete_campaigns_export_and_common_data_are_deduplicated(self):
        with self.assertRaisesRegex(ValueError,'every campaign case'):
            export_plan(self.catalog,self.campaign['identity'],10**7)
        self.complete();wire=io.BytesIO();stream_export(self.catalog,self.campaign['identity'],10**7,wire)
        archive=self.root/'copy.tar.gz';archive.write_bytes(wire.getvalue())
        manifest=verify_download(archive,self.campaign['identity'],10**7)
        self.assertEqual(manifest['case_count'],2)
        self.assertEqual(sum(name.endswith('/bundle-manifest.json') for name in manifest['files']),1)
        self.assertTrue(any(name.endswith('/Executor.xml') for name in manifest['files']))
        self.assertTrue(any(name.endswith('/bench.xml') for name in manifest['files']))
        self.assertFalse((self.root/'cases').exists())
        with self.assertRaisesRegex(ValueError,'byte limit'):export_plan(self.catalog,self.campaign['identity'],100)

    def test_transport_streams_to_new_local_folder_and_verifies_before_completion(self):
        self.complete();wire=io.BytesIO();stream_export(self.catalog,self.campaign['identity'],10**7,wire)
        calls=[]
        def popen(args,**kwargs):calls.append(args);return Process(wire.getvalue())
        client=SshClient(self.profile,popen=popen);progress=[]
        result=client.retrieve(self.campaign['identity'],self.root/'download',max_bytes=10**7,progress=progress.append)
        self.assertTrue(result['verified']);self.assertEqual(result['case_count'],2)
        self.assertEqual(result['archive_sha256'],sha(result['archive_path']))
        self.assertEqual(progress[-1],result['received_bytes'])
        self.assertIn(' export ',calls[0][-1]);self.assertNotIn('base64',calls[0][-1])
        self.assertTrue(Path(result['manifest_path']).is_file())
        self.assertFalse(any(p.is_dir() and p.name=='cases' for p in (self.root/'download').rglob('*')))

    def test_case_range_exports_only_requested_global_case_and_transport_verifies_it(self):
        self.complete();wire=io.BytesIO()
        stream_export(self.catalog,self.campaign['identity'],10**7,wire,case_start=1,case_count=1)
        archive=self.root/'range.tar.gz';archive.write_bytes(wire.getvalue())
        manifest=verify_download(archive,self.campaign['identity'],10**7,case_start=1,case_count=1)
        self.assertEqual(manifest['case_indices'],[1]);self.assertEqual(manifest['total_case_count'],2)
        self.assertTrue(any(n.startswith('common/') for n in manifest['files']))
        self.assertFalse(any(n.startswith('cases/0/') or n=='campaign/cases/0.json' for n in manifest['files']))
        with self.assertRaisesRegex(ValueError,'range differs'):
            verify_download(archive,self.campaign['identity'],10**7)
        calls=[]
        def popen(args,**kwargs):calls.append(args);return Process(wire.getvalue())
        client=SshClient(self.profile,popen=popen)
        result=client.retrieve(self.campaign['identity'],self.root/'range-copy',max_bytes=10**7,case_start=1,case_count=1)
        self.assertEqual(result['case_indices'],[1]);self.assertEqual(result['total_case_count'],2)
        self.assertIn('--case-start 1',calls[0][-1]);self.assertIn('--case-count 1',calls[0][-1])

    def test_range_defaults_and_invalid_bounds(self):
        self.assertEqual(selected_cases(48),list(range(48)))
        self.assertEqual(selected_cases(15000),list(range(500)))
        self.assertEqual(selected_cases(15000,14500),list(range(14500,15000)))
        self.assertEqual(selected_cases(15000,14999),[14999])
        for start,count in ((-1,1),(True,1),(0,0),(0,False),(0,-1),(0,1.5)):
            with self.subTest(start=start,count=count),self.assertRaises(ValueError):validate_case_request(start,count)
        for start,count in ((2,None),(1,2),(0,3)):
            with self.subTest(start=start,count=count),self.assertRaises(ValueError):selected_cases(2,start,count)

    def test_manifest_and_tar_must_contain_exact_requested_cases(self):
        self.complete();wire=io.BytesIO();stream_export(self.catalog,self.campaign['identity'],10**7,wire)
        with tarfile.open(fileobj=io.BytesIO(wire.getvalue()),mode='r:gz') as source:
            original={m.name:source.extractfile(m).read() for m in source.getmembers()}
        for corruption in ('duplicate-indices','missing-index','out-of-bounds','mismatched-total','missing-case-files','wrong-case-directory','duplicate-member'):
            data=dict(original);manifest=json.loads(data['retrieval-manifest.json'])
            if corruption=='duplicate-indices':manifest['case_indices']=[0,0]
            elif corruption=='missing-index':manifest['case_indices']=[0]
            elif corruption=='out-of-bounds':manifest['total_case_count']=1
            elif corruption=='mismatched-total':manifest['total_case_count']=3
            elif corruption=='missing-case-files':
                removed=[n for n in manifest['files'] if n.startswith('cases/1/') or n=='campaign/cases/1.json']
                for name in removed:manifest['files'].pop(name);data.pop(name)
                manifest['uncompressed_bytes']=sum(v['bytes'] for v in manifest['files'].values())
            elif corruption=='wrong-case-directory':
                for name in [n for n in manifest['files'] if n.startswith('cases/1/')]:
                    changed='cases/2/'+name.removeprefix('cases/1/')
                    manifest['files'][changed]=manifest['files'].pop(name);data[changed]=data.pop(name)
            data['retrieval-manifest.json']=canonical(sealed(manifest)).encode()
            target=self.root/(corruption+'.tar.gz')
            with tarfile.open(target,'w:gz') as archive:
                for name,payload in data.items():
                    info=tarfile.TarInfo(name);info.size=len(payload);archive.addfile(info,io.BytesIO(payload))
                if corruption=='duplicate-member':
                    name=next(n for n in data if n.startswith('cases/0/'))
                    info=tarfile.TarInfo(name);info.size=len(data[name]);archive.addfile(info,io.BytesIO(data[name]))
            with self.subTest(corruption=corruption),self.assertRaises(ValueError):
                verify_download(target,self.campaign['identity'],10**7,case_count=2)

    def test_existing_small_whole_campaign_archive_remains_readable(self):
        self.complete();wire=io.BytesIO();stream_export(self.catalog,self.campaign['identity'],10**7,wire)
        with tarfile.open(fileobj=io.BytesIO(wire.getvalue()),mode='r:gz') as source:
            data={m.name:source.extractfile(m).read() for m in source.getmembers()}
        manifest=json.loads(data['retrieval-manifest.json']);manifest['schema']='glue-campaign-retrieval-v1'
        for field in ('case_indices','case_start','total_case_count'):manifest.pop(field)
        data['retrieval-manifest.json']=canonical(sealed(manifest)).encode();target=self.root/'legacy.tar.gz'
        with tarfile.open(target,'w:gz') as archive:
            for name,payload in data.items():
                info=tarfile.TarInfo(name);info.size=len(payload);archive.addfile(info,io.BytesIO(payload))
        self.assertEqual(verify_download(target,self.campaign['identity'],10**7)['case_count'],2)

    def test_shared_inputs_are_hashed_once_per_export_and_changed_inputs_fail_next_export(self):
        self.complete()
        first=read_json(self.catalog.directory(self.campaign['identity'])/'cases/0.json')
        receipt=read_json(Path(first['archive'])/'receipt.json');common=Path(receipt['common_archive'])
        names=['bundle-manifest.json',*read_json(common/'bundle-manifest.json')['files']]
        shared={str((common/name).resolve()) for name in names};counts=Counter()
        def counted(path):
            counts[str(Path(path).resolve())]+=1
            return sha(path)
        with patch('cameo_glue_bridge.layout_worker.sha',side_effect=counted),patch('cameo_glue_bridge.retrieval.sha',side_effect=counted):
            export_plan(self.catalog,self.campaign['identity'],10**7)
            self.assertTrue(all(counts[p]==1 for p in shared))
            export_plan(self.catalog,self.campaign['identity'],10**7)
            self.assertTrue(all(counts[p]==2 for p in shared))
        # Same-size corruption must not survive into a later export request.
        file=common/next(iter(read_json(common/'bundle-manifest.json')['files']))
        original=file.read_bytes();file.write_bytes(bytes([original[0]^1])+original[1:])
        with self.assertRaisesRegex(ValueError,'changed immutable file'):
            export_plan(self.catalog,self.campaign['identity'],10**7)

    def test_shared_proof_never_skips_case_hashes_or_other_bundle_identities(self):
        self.complete();directory=self.catalog.directory(self.campaign['identity'])
        cases=[read_json(directory/'cases'/(str(i)+'.json')) for i in (0,1)]
        requests=[job['request'] for job in self.campaign['jobs']]
        common_verifications={}
        verify_archive(cases[0]['archive'],identity(requests[0]),common_verifications=common_verifications)
        other=Path(cases[1]['archive']);receipt=read_json(other/'receipt.json')
        for field,value in (('bundle_identity','b'*64),('bundle_manifest_sha256','c'*64)):
            changed=deepcopy(receipt);changed[field]=value;atomic_json(other/'receipt.json',sealed(changed))
            with self.assertRaises(ValueError):
                verify_archive(other,identity(requests[1]),common_verifications=common_verifications)
        atomic_json(other/'receipt.json',receipt)
        final=other/receipt['final_configuration']['path'];original=final.read_bytes()
        final.write_bytes(bytes([original[0]^1])+original[1:])
        with self.assertRaisesRegex(ValueError,'file inventory differs'):
            verify_archive(other,identity(requests[1]),common_verifications=common_verifications)

    def test_unsafe_or_tampered_members_are_rejected_and_old_catalog_is_read_only(self):
        for name,expected in [('../outside','Unsafe'),('outputs/data.csv','checksum differs')]:
            data=b'content'
            manifest=sealed(dict(schema='glue-campaign-retrieval-v1',campaign_id=self.campaign['identity'],case_count=1,
                uncompressed_bytes=len(data),files={name:dict(bytes=len(data),sha256='a'*64)}))
            target=self.root/'unsafe.tar.gz'
            with tarfile.open(target,'w:gz') as archive:
                value=canonical(manifest).encode();header=tarfile.TarInfo('retrieval-manifest.json');header.size=len(value);archive.addfile(header,io.BytesIO(value))
                header=tarfile.TarInfo(name);header.size=len(data);archive.addfile(header,io.BytesIO(data))
            with self.assertRaisesRegex(ValueError,expected):verify_download(target,self.campaign['identity'],10**7)
        changed=deepcopy(self.profile['deployment']);changed.pop('identity');changed['max_output_bytes']+=1;changed=sealed(changed)
        reader=Catalog(changed)
        self.assertEqual(reader.status(self.campaign['identity'])['total_cases'],2)
        with self.assertRaisesRegex(ValueError,'another deployment'):reader.submit(self.campaign['identity'])


if __name__=='__main__':unittest.main()
