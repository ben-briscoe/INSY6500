"""Protocol fixtures only: no native optics or remote cluster is launched."""
from copy import deepcopy
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

from cameo_glue_bridge.contracts import (atomic_json, budget_preview, identity, read_json, sealed,
                                        sha, validate_campaign)
from cameo_glue_bridge.console import Console
from cameo_glue_bridge.model_export import export
from cameo_glue_bridge.remote import Catalog, admit_gpu
from cameo_glue_bridge.transport import SshClient


def fixture(root,count=5):
    for name in ('requests','scratch','archive','catalog','socket'): (root/name).mkdir(mode=0o700)
    worker=Path(__file__).resolve().parent/'fixtures/legacy_worker.py'
    release=dict(path=str(root/'release'),closure_identity='a'*64,manifest_sha256='b'*64,checksums_sha256='c'*64)
    python=dict(path=str(root/'python'),manifest_sha256='d'*64)
    policy=sealed(dict(schema='cameo-glue-deployment-v1',campaign_root=str(root/'catalog'),request_root=str(root/'requests'),
        scratch_root=str(root/'scratch'),archive_root=str(root/'archive'),worker_path=str(worker),worker_sha256=sha(worker),
        python_executable='/usr/bin/python3',max_jobs=10000,max_array_tasks=2,max_concurrent_jobs=2,max_cpus_per_task=8,
        max_memory_mb=64000,max_time_s=3600,max_output_bytes=1000000000,partitions=['all'],approved_releases=[release],approved_python=[python],allowed_gpu_names=['A30']))
    jobs=[]
    for i in range(count):
        request=dict(schema='mcao-native-worker-request-v1',run_id='test-'+str(i),worker_sha256=policy['worker_sha256'],
            backend='cuda',cuda_visible_devices='slurm',xml=dict(path=str(root/'requests'/('case'+str(i)+'.xml')),sha256='e'*64),
            inputs=[],release=release,python=python,caps=dict(timeout_s=600,max_output_bytes=100000000),
            scratch_root=policy['scratch_root'],archive_root=policy['archive_root'],cleanup_verified_success=True)
        jobs.append(dict(logical_id=identity(dict(case=i)),mode='none',request=request,request_sha256=identity(request)))
    campaign=sealed(dict(schema='cameo-glue-campaign-v1',deployment_id=policy['identity'],
        model=dict(source_sha256='f'*64,element='AOStudy::AOExperiments::mainStudy'),
        resources=dict(partition='all',max_concurrent_jobs=2,cpus_per_task=2,memory_mb=16000,time_limit_s=900,minimum_gpu_memory_mb=22000,gpu_type=None),jobs=jobs))
    profile=dict(schema='cameo-glue-client-v1',host='10.10.132.43',user='bbriscoe@radhsv.com',port=22,
        remote_python='/usr/bin/python3',remote_module_root='/nfs/home/bbriscoe/mcao/tools/bridge-v1',
        remote_policy='/nfs/home/bbriscoe/mcao/tools/bridge-v1/deployment.json',control_path=str(root/'socket/master'),deployment=policy)
    return policy,campaign,profile


class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.policy,self.campaign,self.profile=fixture(self.root)
        self.calls=[]

    def tearDown(self):self.temp.cleanup()

    def scheduler(self,args):
        self.calls.append(args)
        if args[0]=='sbatch':return str(100+sum(a[0]=='sbatch' for a in self.calls))+';cluster\n'
        if args[0]=='nvidia-smi':return '0, GPU-aaaaaaaa-1111-2222-3333-444444444444, A30, 24000\n1, GPU-bbbbbbbb-1111-2222-3333-444444444444, A30, 24000\n'
        return ''

    def catalog(self,runner=None):
        c=Catalog(self.policy,run_command=runner or self.scheduler);c.register(self.campaign);return c

    def test_serial_vs_parallel_budget_counts_modes(self):
        r=budget_preview(5000,3,720,2)
        self.assertEqual(r['native_mode_cases'],15000)
        self.assertEqual(r['serial_hours'],3000)
        self.assertEqual(r['ideal_parallel_hours'],1500)

    def test_tampered_manifest_rejected(self):
        c=deepcopy(self.campaign);c['jobs'][0]['mode']='mcao'
        with self.assertRaisesRegex(ValueError,'identity differs'):validate_campaign(c,self.policy)

    def test_unapproved_worker_or_gpu_binding_rejected(self):
        for key,value in [('worker_sha256','0'*64),('cuda_visible_devices','0')]:
            c=deepcopy(self.campaign);c['jobs'][0]['request'][key]=value
            c['jobs'][0]['request_sha256']=identity(c['jobs'][0]['request']);c=sealed(c)
            with self.assertRaisesRegex(ValueError,'Worker identity or scheduler'):validate_campaign(c,self.policy)

    def test_path_escape_and_symlink_rejected(self):
        (self.root/'requests/link').symlink_to(self.root/'archive',target_is_directory=True)
        for path in [str(self.root/'requests/../archive/a.xml'),str(self.root/'requests/link/a.xml')]:
            c=deepcopy(self.campaign);c['jobs'][0]['request']['xml']['path']=path
            c['jobs'][0]['request_sha256']=identity(c['jobs'][0]['request']);c=sealed(c)
            with self.assertRaises(ValueError):validate_campaign(c,self.policy)

    def test_stageout_time_and_resource_caps_rejected(self):
        for seconds in [899,900,1000]:
            c=deepcopy(self.campaign);c['jobs'][0]['request']['caps']['timeout_s']=seconds
            c['jobs'][0]['request_sha256']=identity(c['jobs'][0]['request']);c=sealed(c)
            with self.assertRaisesRegex(ValueError,'120 seconds'):validate_campaign(c,self.policy)
        c=deepcopy(self.campaign);c['resources']['max_concurrent_jobs']=3;c=sealed(c)
        with self.assertRaises(ValueError):validate_campaign(c,self.policy)

    def test_register_idempotent_and_lists_remote_records(self):
        c=self.catalog();path=c.directory(self.campaign['identity'])/'summary.json';before=path.read_bytes()
        c.register(self.campaign)
        self.assertEqual(before,path.read_bytes());self.assertEqual(len(c.list()['campaigns']),1)
        self.assertEqual(c.status(self.campaign['identity'])['counts'],{'pending':5})

    def test_submit_chunks_and_reconnect_do_not_duplicate(self):
        c=self.catalog();r=c.submit(self.campaign['identity']);c.submit(self.campaign['identity'])
        calls=[a for a in self.calls if a[0]=='sbatch']
        self.assertEqual(len(calls),3)
        self.assertIn('--array=0-1%2',calls[0]);self.assertIn('--array=0-0%2',calls[2])
        self.assertIn('--dependency=afterany:101',calls[1]);self.assertIn('--dependency=afterany:102',calls[2])
        self.assertFalse(r['complete'])

    def test_dropped_reply_recovers_exact_live_job_without_resubmit(self):
        def uncertain(args):
            if args[0]=='sbatch':raise RuntimeError('SSH reply lost after job acceptance')
            return ''
        c=self.catalog(uncertain)
        with self.assertRaises(RuntimeError):c.submit(self.campaign['identity'])
        name='cg-'+self.campaign['identity']+'-0'
        def recovered(args):
            if args[0]=='squeue' and '--name='+name in args:return '777|'+name+'\n'
            return self.scheduler(args)
        c.run_command=recovered;c.submit(self.campaign['identity'])
        calls=[a for a in self.calls if a[0]=='sbatch']
        self.assertEqual(len(calls),2);self.assertIn('--dependency=afterany:777',calls[0])

    def test_ambiguous_completed_submission_never_retries(self):
        def uncertain(args):raise RuntimeError('Lost response')
        c=self.catalog(uncertain)
        with self.assertRaises(RuntimeError):c.submit(self.campaign['identity'])
        c.run_command=self.scheduler
        with self.assertRaisesRegex(RuntimeError,'ambiguous'):c.submit(self.campaign['identity'])
        self.assertFalse(any(a[0]=='sbatch' for a in self.calls))

    def test_array_recovery_deduplicates_base_job_id(self):
        def uncertain(args):raise RuntimeError('Lost accepted-array response')
        c=self.catalog(uncertain)
        with self.assertRaises(RuntimeError):c.submit(self.campaign['identity'])
        name='cg-'+self.campaign['identity']+'-0'
        def recovered(args):
            if args[0]=='squeue'and '--name='+name in args:
                self.assertIn('--format=%F|%j',args)
                return '777|'+name+'\n777|'+name+'\n'
            return self.scheduler(args)
        c.run_command=recovered;c.submit(self.campaign['identity'])
        self.assertEqual(len([x for x in self.calls if x[0]=='sbatch']),2)

    def test_lost_task_is_not_reported_running_forever(self):
        c=self.catalog();c.submit(self.campaign['identity'])
        atomic_json(c.directory(self.campaign['identity'])/'cases/0.json',dict(index=0,logical_id=self.campaign['jobs'][0]['logical_id'],status='running'))
        state=c.status(self.campaign['identity'])
        self.assertEqual(state['cases'][0]['status'],'requires-review')
        self.assertIn('absent from the live queue',state['cases'][0]['reason'])

    def test_duplicate_run_id_cannot_inflate_completed_cases(self):
        campaign=deepcopy(self.campaign)
        campaign['jobs'][1]['request']['run_id']=campaign['jobs'][0]['request']['run_id']
        campaign['jobs'][1]['request_sha256']=identity(campaign['jobs'][1]['request']);campaign=sealed(campaign)
        with self.assertRaisesRegex(ValueError,'Distinct native cases'):validate_campaign(campaign,self.policy)

    def test_cancel_only_recorded_jobs(self):
        c=self.catalog();c.submit(self.campaign['identity'])
        records=read_json(c.directory(self.campaign['identity'])/'submissions.json')['chunks']
        def live(args):
            if args[0]=='squeue'and '--format=%F|%j'in args:
                return '\n'.join(r['slurm_job_id']+'|'+r['exact_job_name']for r in records.values())
            return self.scheduler(args)
        c.run_command=live;c.cancel(self.campaign['identity'])
        self.assertIn(['scancel','101','102','103'],self.calls)
        with self.assertRaisesRegex(ValueError,'paused/cancelled'):c.submit(self.campaign['identity'])

    def test_cancel_refuses_reused_scheduler_id(self):
        c=self.catalog();c.submit(self.campaign['identity'])
        c.run_command=lambda args:'101|another-campaign\n'if args[0]=='squeue'else self.scheduler(args)
        with self.assertRaisesRegex(ValueError,'refusing to cancel'):c.cancel(self.campaign['identity'])
        self.assertFalse(any(args[0]=='scancel'for args in self.calls))

    def test_unverified_gpu_deployment_cannot_submit(self):
        policy=deepcopy(self.policy);policy['gpu_scheduler_verified']=False;policy=sealed(policy)
        campaign=deepcopy(self.campaign);campaign['deployment_id']=policy['identity'];campaign=sealed(campaign)
        c=Catalog(policy,run_command=self.scheduler);c.register(campaign)
        with self.assertRaisesRegex(ValueError,'GPU scheduling is not yet verified'):c.submit(campaign['identity'])
        self.assertFalse(any(args[0]=='sbatch'for args in self.calls))

    def test_worker_will_not_pick_a_gpu_outside_slurm(self):
        c=self.catalog()
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaisesRegex(ValueError,'allocated Slurm'):c.worker(self.campaign['identity'],0)

    def test_insufficient_gpu_memory_is_visible_without_acquisition(self):
        c=self.catalog(lambda args:'0, GPU-aaaaaaaa-1111-2222-3333-444444444444, A30, 8000\n' if args[0]=='nvidia-smi' else '')
        with patch.dict(os.environ,dict(SLURM_JOB_ID='100',SLURM_ARRAY_TASK_ID='0',CUDA_VISIBLE_DEVICES='1')):
            r=c.worker(self.campaign['identity'],0)
        self.assertEqual(r['status'],'rejected-before-acquisition');self.assertEqual(r['native_invocations'],0)

    def test_archive_verification_failure_pauses_without_scratch_deletion(self):
        c=self.catalog()
        marker=self.root/'scratch/retained.bin';marker.write_bytes(b'recoverable fixture')
        with patch.dict(os.environ,dict(SLURM_JOB_ID='100',SLURM_ARRAY_TASK_ID='0',CUDA_VISIBLE_DEVICES='1')):
            with patch('cameo_glue_bridge.remote.subprocess.run',return_value=subprocess.CompletedProcess([],0)):
                r=c.worker(self.campaign['identity'],0)
        self.assertEqual(r['status'],'requires-review');self.assertTrue(marker.exists())
        self.assertTrue(c.status(self.campaign['identity'])['paused'])
        self.assertEqual(read_json(c.directory(self.campaign['identity'])/'cases/0-attempt/native-request.json')['cuda_visible_devices'],'1')

    def test_ssh_arguments_preserve_host_verification_and_no_password(self):
        calls=[]
        def run(args,**kwargs):calls.append((args,kwargs));return subprocess.CompletedProcess(args,0,'{}','')
        client=SshClient(self.profile,run=run);client.invoke('status',campaign_id=self.campaign['identity'])
        args,kw=calls[0]
        self.assertIn('StrictHostKeyChecking=yes',args);self.assertIn('BatchMode=yes',args)
        self.assertNotIn('password',json.dumps(args+list(kw)))
        bad=deepcopy(self.profile);bad['host']='host;touch /tmp/no'
        with self.assertRaises(ValueError):SshClient(bad)

    def test_numeric_cuda_binding_does_not_select_nvidia_smi_ordinal(self):
        query='0, GPU-aaaaaaaa-1111-2222-3333-444444444444, A30, 24000\n1, GPU-bbbbbbbb-1111-2222-3333-444444444444, P2200, 5000\n'
        with self.assertRaisesRegex(ValueError,'cannot be established'):admit_gpu('0',query,self.policy,22000)
        r=admit_gpu('GPU-aaaaaaaa-1111-2222-3333-444444444444',query,self.policy,22000)
        self.assertEqual(r['minimum_reported_memory_mb'],24000)

    def test_loopback_console_rejects_missing_token_and_cross_origin(self):
        class Client:
            def connected(self):return True
        console=Console(self.profile,self.root/'console',client=Client())
        server=ThreadingHTTPServer(('127.0.0.1',0),console.handler());thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url='http://127.0.0.1:'+str(server.server_port)
        try:
            with self.assertRaises(urllib.error.HTTPError)as error:urllib.request.urlopen(url+'/api/health')
            self.assertEqual(error.exception.code,403)
            request=urllib.request.Request(url+'/api/connection',headers={'Authorization':'Bearer '+console.token})
            self.assertTrue(json.load(urllib.request.urlopen(request))['connected'])
            request=urllib.request.Request(url+'/api/cancel',data=b'{}',headers={'Authorization':'Bearer '+console.token,'Content-Type':'application/json','Origin':'https://unrelated.invalid'})
            with self.assertRaises(urllib.error.HTTPError)as error:urllib.request.urlopen(request)
            self.assertEqual(error.exception.code,400)
        finally:server.shutdown();server.server_close();thread.join(timeout=3)


class ModelExportTest(unittest.TestCase):
    def test_actual_validated_model_exports_same_literals(self):
        root=Path(__file__).resolve().parent/'fixtures/sysml'
        self.assertEqual(export(root/'AdaptiveOptics.sysml'),read_json(root/'campaign-definition.json'))

    def test_narrow_export_rejects_expressions(self):
        root=Path(__file__).resolve().parent/'fixtures/sysml'
        text=(root/'AdaptiveOptics.sysml').read_text().replace(':>> sampleCount = 4;',':>> sampleCount = 2 + 2;')
        with tempfile.TemporaryDirectory()as directory:
            p=Path(directory)/'invalid.sysml';p.write_text(text)
            with self.assertRaisesRegex(ValueError,'not an unevaluated expression'):export(p)


if __name__=='__main__':unittest.main()
