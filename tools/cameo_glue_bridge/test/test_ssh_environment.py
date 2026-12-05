"""System OpenSSH must not load the simulator bundle's OpenSSL libraries."""
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from cameo_glue_bridge.contracts import atomic_json, sealed, sha
from cameo_glue_bridge.transport import SshClient
from test_bridge import fixture


class Process:
    def __init__(self, response=None):
        self.stdin=io.BytesIO();self.stdout=io.BytesIO(b'compressed fixture');self.returncode=0
        self.response=response

    def wait(self,timeout=None):return self.returncode
    def poll(self):return self.returncode
    def kill(self):self.returncode=-9
    def communicate(self,timeout=None):return json.dumps(self.response).encode(),b''


class SshEnvironmentTest(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name);_,self.campaign,self.profile=fixture(self.root)
        self.patch=patch.dict(os.environ,dict(LD_LIBRARY_PATH='/simulator/openssl/lib',
            LD_PRELOAD='/simulator/instrument.so',SSH_AUTH_SOCK='/private/ssh-agent',
            HOME=str(self.root),PATH='/host/tools:/usr/bin',WSL_DISTRO_NAME='FixtureDistro',
            OPTICS_UNRELATED_SETTING='retain-me'))
        self.patch.start();self.addCleanup(self.patch.stop)
        self.original=dict(os.environ);self.expected=dict(self.original)
        self.expected.pop('LD_LIBRARY_PATH');self.expected.pop('LD_PRELOAD')
        self.calls=[]

    def check_environment(self,args,kwargs):
        self.assertEqual(kwargs['env'],self.expected)
        self.assertIsNot(kwargs['env'],os.environ)
        self.assertEqual(dict(os.environ),self.original)
        self.calls.append(args)

    def test_checks_disconnect_and_campaign_operations_use_only_host_loader_settings(self):
        connected=True

        def run(args,**kwargs):
            nonlocal connected
            self.check_environment(args,kwargs)
            code=0
            if '-O' in args:
                operation=args[args.index('-O')+1]
                if operation=='check':code=0 if connected else 255
                else:connected=False
            return subprocess.CompletedProcess(args,code,'{}','')

        client=SshClient(self.profile,run=run)
        self.assertTrue(client.connected())
        self.assertEqual(client.invoke('list'),{})
        self.assertFalse(client.disconnect()['connected'])
        self.assertTrue(any('exit' in call for call in self.calls))
        self.assertEqual(dict(os.environ),self.original)

    def test_local_login_terminal_inherits_the_same_isolated_environment(self):
        def run(args,**kwargs):
            self.check_environment(args,kwargs)
            return subprocess.CompletedProcess(args,255,'','no active fixture master')

        def popen(args,**kwargs):
            self.check_environment(args,kwargs)
            self.assertEqual(args[0],'wt.exe')
            self.assertIn('ssh',args)
            return Process()

        result=SshClient(self.profile,run=run,popen=popen).open_login_terminal()
        self.assertEqual(result['status'],'local-login-terminal-opened')
        self.assertEqual(len(self.calls),2)

    def test_retrieval_stream_uses_isolation_without_changing_parent_environment(self):
        def popen(args,**kwargs):
            self.check_environment(args,kwargs)
            return Process()

        manifest=dict(uncompressed_bytes=10,files={},case_count=1)
        with patch('cameo_glue_bridge.retrieval.verify_download',return_value=manifest):
            result=SshClient(self.profile,popen=popen).retrieve(self.campaign['identity'],self.root/'retrieved')
        self.assertTrue(result['verified'])
        self.assertIn(' export ',self.calls[0][-1])
        self.assertEqual(dict(os.environ),self.original)

    def test_staging_stream_uses_isolation_and_preserves_verified_bundle_contract(self):
        directory=self.root/'bundle';directory.mkdir()
        manifest=sealed(dict(schema='fixture-bundle-v1',files={}))
        atomic_json(directory/'bundle-manifest.json',manifest)
        response=dict(verified=True,bundle_identity=manifest['identity'],
                      manifest_sha256=sha(directory/'bundle-manifest.json'))

        def popen(args,**kwargs):
            self.check_environment(args,kwargs)
            return Process(response)

        self.assertEqual(SshClient(self.profile,popen=popen).stage_bundle(directory),response)
        self.assertTrue(self.calls[0][-1].endswith(' stage'))
        self.assertEqual(dict(os.environ),self.original)


if __name__=='__main__':unittest.main()
