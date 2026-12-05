"""Workspace API checks; local fixtures never launch SSH, Slurm or Glue."""
from copy import deepcopy
import hashlib
from http.server import ThreadingHTTPServer
import io
import json
from pathlib import Path
import tarfile
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

from cameo_glue_bridge.console import Console
from cameo_glue_bridge.contracts import atomic_json, read_json, sha
from cameo_glue_bridge.layout_campaign import prepare
from test_layout_pipeline import fixture


CAMPAIGN = 'a'*64


class WorkspaceClient:
    """Public client protocol only; completion is supplied by catalog fixtures."""
    def __init__(self):
        self.calls = []
        self.retrieve_calls = []
        self.release_transfer = threading.Event()
        self.status_error = None
        self.transfer_error = None
        self.register_error = None
        self.live = False
        self.current_status = dict(schema='cameo-glue-campaign-status-v1', campaign_id=CAMPAIGN,
            observed_utc='2026-11-09T10:00:00+00:00', total_cases=2,
            counts={'verified-complete': 1, 'requires-review': 1}, complete=False,
            cases=[dict(index=0, logical_id='b'*64, status='verified-complete'),
                   dict(index=1, logical_id='c'*64, status='requires-review',
                        reason='Absent from live queue without a verified archive')],
            scheduler='', scheduler_error=None, paused=None, cancel_requested=False)

    def connected(self): return self.live

    def invoke(self, name, **arguments):
        self.calls.append((name, arguments))
        if name == 'list':
            return dict(schema='cameo-glue-campaign-list-v1', campaigns=[dict(campaign_id=CAMPAIGN,
                model=dict(element='ArbitraryStudy::Experiment', source_sha256='d'*64), native_cases=2,
                registered_utc='2026-11-09T09:00:00+00:00')])
        if name == 'status':
            if self.status_error: raise RuntimeError(self.status_error)
            return deepcopy(self.current_status)
        if name == 'register':
            if self.register_error: raise RuntimeError(self.register_error)
            campaign = arguments['campaign']
            return dict(campaign_id=campaign['identity'], status='registered', native_cases=len(campaign['jobs']))
        if name == 'submit':
            return dict(self.current_status, campaign_id=arguments['campaign_id'])
        raise AssertionError('Unexpected remote action: '+name)

    def retrieve(self, campaign_id, destination, *, max_bytes, progress=None,case_start=0,case_count=None):
        self.retrieve_calls.append((campaign_id, str(destination), max_bytes))
        self.last_retrieval_range=(case_start,case_count)
        if self.transfer_error: raise RuntimeError(self.transfer_error)
        if not self.current_status['complete']:
            raise ValueError('Campaign has unverified cases')
        if progress: progress(32)
        if not self.release_transfer.wait(timeout=5):
            raise RuntimeError('Test did not release the bounded fixture transfer')
        target = Path(destination); target.mkdir(parents=True, exist_ok=True)
        archive = target/'completed-results.tar.gz'
        with tarfile.open(archive, 'w:gz') as stream:
            content = b'case,power_W\nfixture,0.000001\n'
            info = tarfile.TarInfo('runs/fixture/metrics.csv'); info.size = len(content)
            stream.addfile(info, io.BytesIO(content))
        checksum = sha(archive)
        manifest = target/'retrieval-manifest.json'
        atomic_json(manifest, dict(campaign_id=campaign_id, verified=True, archive_sha256=checksum))
        if progress: progress(archive.stat().st_size)
        return dict(campaign_id=campaign_id, verified=True, archive_path=str(archive), manifest_path=str(manifest),
            archive_sha256=checksum, received_bytes=archive.stat().st_size, uncompressed_bytes=len(content), file_count=1)


class ConsoleWorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.study, self.definition, self.profile = fixture(self.root)
        self.client = WorkspaceClient()
        self.state = self.root/'console'
        self.console = Console(self.profile, self.state, client=self.client)
        self.server = None

    def tearDown(self):
        self.client.release_transfer.set()
        if self.server:
            self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=3)
        self.temporary.cleanup()

    def load(self):
        return self.console.operation('generic-load', dict(path=str(self.study)))

    def update_layout(self, index, *, qualification=None, asset_qualification=None):
        reference = self.definition['layouts'][index]
        path = self.study.parent/reference['path']
        layout = read_json(path)
        if qualification is not None: layout['qualification'] = qualification
        if asset_qualification is not None:
            asset = layout['assets'][0]; source = path.parent/asset['path']
            document = read_json(source); document['qualification'] = asset_qualification
            atomic_json(source, document); asset['sha256'] = sha(source)
        atomic_json(path, layout); reference['sha256'] = sha(path)
        atomic_json(self.study, self.definition)

    def start_http(self):
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), self.console.handler())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.url = 'http://127.0.0.1:'+str(self.server.server_port)

    def request(self, endpoint, *, method='GET', data=None, token=True, origin=None, content_type='application/json'):
        headers = {}
        if token: headers['Authorization'] = 'Bearer '+self.console.token
        body = None
        if method == 'POST':
            headers.update(Origin=self.url if origin is None else origin, **{'Content-Type': content_type})
            body = json.dumps({} if data is None else data).encode()
        request = urllib.request.Request(self.url+'/api/'+endpoint, data=body, headers=headers, method=method)
        with urllib.request.urlopen(request, timeout=3) as response: return json.load(response)

    def wait_transfer(self, identifier, status):
        deadline = time.monotonic()+3
        while time.monotonic() < deadline:
            transfers = self.console.operation('retrievals', {})['transfers']
            record = next((v for v in transfers if v['transfer_id'] == identifier), None)
            if record and record['status'] == status: return record
            time.sleep(.01)
        self.fail('Transfer did not reach '+status)

    def test_offline_catalog_shows_verified_package_but_preserves_unqualified_readiness(self):
        empty = self.console.operation('catalog', {})
        self.assertFalse(empty['loaded']); self.assertEqual(empty['layouts'], [])
        self.assertTrue(empty['sampling_methods'])
        self.update_layout(0, qualification=dict(status='mechanics-only', research_ready=False,
            note='Wiring fixture, not measured optical calibration'))
        self.load()
        catalog = self.console.operation('catalog', {})
        self.assertTrue(catalog['loaded']); self.assertEqual(len(catalog['layouts']), 2)
        entries = {v['layout_id']: v for v in catalog['layouts']}
        first = entries['three-station-bench']; second = entries['other-bench']
        self.assertTrue(first['verified'])
        self.assertEqual(first['readiness']['state'], 'mechanics-fixture')
        self.assertFalse(first['readiness']['research_ready'])
        self.assertEqual(second['readiness']['state'], 'unqualified')
        self.assertFalse(second['readiness']['research_ready'])
        self.assertEqual(self.client.calls, [])

    def test_campaign_groups_survive_reopen_without_remote_mutations_or_changed_status(self):
        self.start_http()
        group = self.request('campaign-group-register', method='POST', data=dict(label='An arbitrary study',
            campaign_ids=['b'*64, CAMPAIGN], member_labels={CAMPAIGN:'First configuration', 'b'*64:'Second configuration'}))
        self.assertEqual(group['campaign_ids'], [CAMPAIGN, 'b'*64])
        self.assertEqual(self.client.calls, [])
        repeated = self.console.operation('campaign-group-register', group)
        self.assertEqual(repeated, group)
        reopened = Console(self.profile, self.state, client=self.client)
        self.assertEqual(reopened.operation('campaign-groups', {})['groups'], [group])
        result = reopened.operation('campaigns', {})
        self.assertEqual(result['groups'], [group])
        self.assertEqual(result['campaigns'][0]['counts'], self.client.current_status['counts'])
        self.assertEqual([name for name, _ in self.client.calls], ['list', 'status'])
        self.assertEqual((self.state/'campaign-groups'/(group['group_id']+'.json')).stat().st_mode & 0o077, 0)

    def test_campaign_groups_reject_invalid_members_and_ambiguous_parents(self):
        for payload in (dict(label='Study',campaign_ids=[CAMPAIGN,CAMPAIGN]),
                        dict(label='Study',campaign_ids=['../../escape']),
                        dict(label='Study',campaign_ids=[]),
                        dict(label='Bad\nlabel',campaign_ids=[CAMPAIGN]),
                        dict(label='Study',campaign_ids=[CAMPAIGN],member_labels={'b'*64:'Not a member'})):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                self.console.operation('campaign-group-register', payload)
        self.assertEqual(self.console.campaign_groups(), [])
        self.console.operation('campaign-group-register',dict(label='First',campaign_ids=[CAMPAIGN]))
        with self.assertRaisesRegex(ValueError,'already belongs'):
            self.console.operation('campaign-group-register',dict(label='Second',campaign_ids=[CAMPAIGN,'b'*64]))
        self.assertEqual(self.client.calls, [])

    def test_campaign_layout_descriptors_reject_overlapping_or_invalid_indices(self):
        good=dict(layout_id='arbitrary-optics',label='Arbitrary optics',case_indices=[0,2])
        for entries in ([good,dict(layout_id='other',label='Other',case_indices=[2,3])],
                        [dict(good,case_indices=[True])], [dict(good,case_indices=[-1])],
                        [dict(good,case_indices=[0,0])], [dict(good,layout_id='../escape')]):
            with self.subTest(entries=entries),self.assertRaises(ValueError):
                self.console.operation('campaign-group-register',dict(label='Study',campaign_ids=[CAMPAIGN],
                    member_layouts={CAMPAIGN:entries}))
        self.assertEqual(self.console.campaign_groups(),[])
        self.assertEqual(self.client.calls,[])

    def test_batch_layout_metadata_merges_without_losing_other_members(self):
        first=dict(layout_id='near-optics',label='Near optics',case_indices=[0,1])
        second=dict(layout_id='far-optics',label='Far optics',case_indices=[0,1,2])
        group=self.console.operation('campaign-group-register',dict(label='Study',campaign_ids=[CAMPAIGN,'b'*64],
            member_layouts={CAMPAIGN:[first]}))
        result=self.console.operation('campaign-group-register',dict(group_id=group['group_id'],label='Study',
            campaign_ids=group['campaign_ids'],member_layouts={'b'*64:[second]}))
        self.assertEqual(result['member_layouts'],{CAMPAIGN:[first],'b'*64:[second]})
        reopened=Console(self.profile,self.state,client=self.client)
        self.assertEqual(reopened.campaign_groups(),[result])

    def test_status_cases_gain_layout_names_without_changing_live_progress_or_existing_ids(self):
        self.console.operation('campaign-group-register',dict(label='Study',campaign_ids=[CAMPAIGN],member_layouts={CAMPAIGN:[
            dict(layout_id='first-optics',label='First optics',case_indices=[0]),
            dict(layout_id='second-optics',label='Second optics',case_indices=[1])]}))
        result=self.console.operation('status',dict(campaign_id=CAMPAIGN))
        self.assertEqual(result['cases'][0]['layout_id'],'first-optics')
        self.assertEqual(result['cases'][1]['layout_label'],'Second optics')
        self.assertEqual(result['counts'],self.client.current_status['counts'])
        self.assertNotIn('layout_id',self.client.current_status['cases'][0])
        self.client.current_status['cases'][0]['layout_id']='independently-recorded'
        result=self.console.operation('status',dict(campaign_id=CAMPAIGN))
        self.assertEqual(result['cases'][0]['layout_id'],'independently-recorded')
        self.assertNotIn('layout_label',result['cases'][0])

    def test_registration_derives_layout_totals_and_labels_from_validated_jobs_and_catalog(self):
        expected={}
        for index,reference in enumerate(self.definition['layouts']):
            path=self.study.parent/reference['path'];layout=read_json(path)
            layout['label']='Distinct arrangement '+str(index+1)
            atomic_json(path,layout);reference['sha256']=sha(path)
            expected[layout['layout_id']]=layout['label']
        atomic_json(self.study,self.definition);self.load()
        campaign=prepare(self.study,self.profile,self.root/'layout-described')['campaign']
        result=self.console.operation('register',dict(campaign=campaign))
        entries=result['campaign_group']['member_layouts'][campaign['identity']]
        self.assertEqual({entry['layout_id']:entry['label']for entry in entries},expected)
        self.assertEqual(sum(len(entry['case_indices'])for entry in entries),len(campaign['jobs']))
        for entry in entries:
            self.assertEqual(entry['case_indices'],[index for index,job in enumerate(campaign['jobs'])
                if job['layout_id']==entry['layout_id']])
        self.assertNotIn('counts',entries[0])

    def test_register_and_submit_automatically_keep_one_parent_with_the_study_name(self):
        self.load()
        campaign = prepare(self.study,self.profile,self.root/'group-prepared')['campaign']
        registered = self.console.operation('register',dict(campaign=campaign))
        group = registered['campaign_group']
        self.assertEqual(group['label'],self.definition['study_id'])
        self.assertEqual(group['campaign_ids'],[campaign['identity']])
        submitted = self.console.operation('submit',dict(campaign_id=campaign['identity']))
        self.assertEqual(submitted['campaign_group'],group)
        self.assertEqual(self.console.campaign_groups(),[group])
        self.assertEqual([name for name, _ in self.client.calls],['register','submit'])

    def test_register_can_declare_a_batch_parent_and_failed_registration_creates_no_group(self):
        campaign = prepare(self.study,self.profile,self.root/'batch-prepared')['campaign']
        definition = dict(label='Batch study', campaign_ids=[campaign['identity'],'b'*64],
            member_labels={campaign['identity']:'Configuration A','b'*64:'Configuration B'})
        self.client.register_error='Remote registration unavailable'
        with self.assertRaisesRegex(RuntimeError,'unavailable'):
            self.console.operation('register',dict(campaign=campaign,campaign_group=definition))
        self.assertEqual(self.console.campaign_groups(),[])
        self.client.register_error=None
        group=self.console.operation('register',dict(campaign=campaign,campaign_group=definition))['campaign_group']
        reused=self.console.operation('submit',dict(campaign_id=campaign['identity'],campaign_group=group['group_id']))
        self.assertEqual(reused['campaign_group'],group)
        self.assertEqual(self.console.campaign_groups(),[group])

    def test_explicit_unqualified_asset_overrides_declared_research_ready_layout(self):
        self.update_layout(0, qualification=dict(status='qualified', research_ready=True),
                           asset_qualification='mechanics-only')
        self.load()
        entry = next(v for v in self.console.operation('catalog', {})['layouts']
                     if v['layout_id'] == 'three-station-bench')
        self.assertEqual(entry['readiness']['state'], 'mechanics-fixture')
        self.assertFalse(entry['readiness']['research_ready'])
        self.assertTrue(entry['readiness']['notes'])

    def test_subset_selection_preserves_available_layouts_and_uint64_seed_after_reopen(self):
        self.load()
        subset = deepcopy(self.definition)
        subset['layouts'] = subset['layouts'][:1]
        subset['sampling']['seed'] = str(2**64-1)
        self.console.operation('generic-save', dict(path=str(self.study), definition=subset))
        reopened = Console(self.profile, self.state, client=self.client)
        catalog = reopened.operation('catalog', {})
        self.assertEqual(len(catalog['layouts']), 2)
        selected = {v['layout_id'] for v in catalog['layouts'] if v['selected']}
        self.assertEqual(selected, {'three-station-bench'})
        self.assertEqual(catalog['definition']['sampling']['seed'], str(2**64-1))
        preview = reopened.operation('generic-preview', dict(path=str(self.study), definition=catalog['definition']))
        self.assertEqual(preview['native_cases'], 8)
        self.assertEqual(preview['physical_scenarios'], 8)
        self.assertEqual(preview['native_invocations'], 0)
        self.assertEqual(self.client.calls, [])

    def test_catalog_never_verifies_a_changed_asset(self):
        self.load()
        reference = self.definition['layouts'][0]
        layout_path = self.study.parent/reference['path']
        layout = read_json(layout_path)
        (layout_path.parent/layout['assets'][0]['path']).write_text('{"bias":999}')
        try:
            catalog = self.console.operation('catalog', {})
        except ValueError:
            return
        entry = next(v for v in catalog['layouts'] if v['path'] == reference['path'])
        self.assertFalse(entry['verified'])
        self.assertFalse(entry['readiness']['research_ready'])

    def test_campaign_workspace_does_not_treat_absent_slurm_task_as_complete(self):
        self.client.live = True
        result = self.console.operation('campaigns', {})
        record = result['campaigns'][0]
        self.assertEqual(record['counts'], {'verified-complete': 1, 'requires-review': 1})
        self.assertEqual(record['total_cases'], 2)
        self.assertEqual(record['progress_percent'], 50)
        self.assertFalse(record['complete']); self.assertFalse(record['retrievable'])
        self.client.status_error = 'Cluster connection is unavailable'
        record = self.console.operation('campaigns', {})['campaigns'][0]
        self.assertTrue(record['status_error'])
        self.assertFalse(record['complete']); self.assertFalse(record['retrievable'])

    def test_retrieval_is_background_compressed_verified_and_durable_across_reopen(self):
        self.client.live = True
        self.client.current_status.update(complete=True, counts={'verified-complete': 2})
        self.client.current_status['cases'][1]['status'] = 'verified-complete'
        destination = self.root/'downloaded-results'
        started = self.console.operation('retrieve', dict(campaign_id=CAMPAIGN, destination=str(destination), max_bytes=100000))
        self.assertEqual(started['status'], 'running')
        identifier = started['transfer_id']
        running = self.wait_transfer(identifier, 'running')
        self.assertEqual(running['campaign_id'], CAMPAIGN)
        self.client.release_transfer.set()
        complete = self.wait_transfer(identifier, 'complete')
        self.assertEqual(len(self.client.retrieve_calls), 1)
        archive = Path(complete['archive_path'])
        self.assertEqual(archive.read_bytes()[:2], b'\x1f\x8b')
        with tarfile.open(archive, 'r:gz') as stream:
            self.assertEqual(stream.extractfile('runs/fixture/metrics.csv').read(), b'case,power_W\nfixture,0.000001\n')
        self.assertEqual(read_json(complete['manifest_path'])['archive_sha256'], hashlib.sha256(archive.read_bytes()).hexdigest())
        reopened = Console(self.profile, self.state, client=self.client)
        stored = next(v for v in reopened.operation('retrievals', {})['transfers'] if v['transfer_id'] == identifier)
        self.assertEqual(stored['status'], 'complete')
        self.assertEqual(stored['archive_path'], str(archive))

    def test_retrieval_failure_is_not_reported_as_complete(self):
        self.client.live = True
        self.client.current_status.update(complete=True, counts={'verified-complete': 2})
        self.client.current_status['cases'][1]['status'] = 'verified-complete'
        self.client.transfer_error = 'Archive checksum verification failed'
        record = self.console.operation('retrieve', dict(campaign_id=CAMPAIGN,
            destination=str(self.root/'bad-transfer'), max_bytes=100000))
        failure = self.wait_transfer(record['transfer_id'], 'failed')
        self.assertIn('checksum', failure['error'])
        self.assertFalse(failure.get('archive_path'))

    def test_retrieval_case_selection_is_validated_and_forwarded(self):
        self.client.current_status.update(complete=True,counts={'verified-complete':2})
        self.client.current_status['cases'][1]['status']='verified-complete'
        payload=dict(campaign_id=CAMPAIGN,destination=str(self.root/'range-transfer'),max_bytes=100000)
        for start,count in ((-1,1),(0,0),(False,1),(0,1.5)):
            with self.subTest(start=start,count=count),self.assertRaises(ValueError):
                self.console.operation('retrieve',dict(payload,case_start=start,case_count=count))
        self.assertFalse(self.client.retrieve_calls)
        self.client.release_transfer.set()
        started=self.console.operation('retrieve',dict(payload,case_start=1,case_count=1))
        record=self.wait_transfer(started['transfer_id'],'complete')
        self.assertEqual(self.client.last_retrieval_range,(1,1))
        self.assertEqual((record['case_start'],record['case_count']),(1,1))

    def test_workspace_reads_and_retrieval_mutation_enforce_auth_origin_and_methods(self):
        self.start_http()
        for endpoint, method, token, origin, content_type, expected in (
            ('catalog', 'GET', False, None, 'application/json', 403),
            ('retrievals', 'GET', False, None, 'application/json', 403),
            ('catalog', 'POST', True, None, 'application/json', 400),
            ('campaign-groups', 'GET', False, None, 'application/json', 403),
            ('campaign-groups', 'POST', True, None, 'application/json', 400),
            ('campaign-group-register', 'GET', True, None, 'application/json', 400),
            ('campaign-group-register', 'POST', False, None, 'application/json', 403),
            ('retrieve', 'GET', True, None, 'application/json', 400),
            ('retrieve', 'POST', False, None, 'application/json', 403),
            ('retrieve', 'POST', True, 'https://unrelated.invalid', 'application/json', 400),
            ('retrieve', 'POST', True, None, 'text/plain', 400),
            ('submit', 'GET', True, None, 'application/json', 400),
        ):
            with self.subTest(endpoint=endpoint, method=method, origin=origin):
                with self.assertRaises(urllib.error.HTTPError) as error:
                    self.request(endpoint, method=method, token=token, origin=origin, content_type=content_type,
                        data=dict(campaign_id=CAMPAIGN, destination=str(self.root/'download')))
                self.assertEqual(error.exception.code, expected)
                error.exception.close()
        self.assertEqual(self.client.retrieve_calls, [])
        self.assertEqual(self.client.calls, [])
        self.assertFalse(self.request('catalog')['loaded'])
        self.assertEqual(self.request('retrievals')['transfers'], [])


if __name__ == '__main__': unittest.main()
