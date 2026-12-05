"""Explicit SSH-account selection keeps passwords in native OpenSSH."""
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

from cameo_glue_bridge.console import Console
from cameo_glue_bridge.transport import SshClient
from test_bridge import fixture


class LoginTest(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name);_,_,self.profile=fixture(self.root)
        self.original=deepcopy(self.profile)
        self.calls=[];self.terminals=[];self.live=False

    def client(self):
        def run(args,**kwargs):
            self.calls.append((args,kwargs))
            self.assertIn('-O',args)
            self.assertIn('BatchMode=yes',args)
            self.assertEqual(kwargs['stdin'],subprocess.DEVNULL)
            return subprocess.CompletedProcess(args,0 if self.live else 255,'','')

        def popen(args,**kwargs):
            self.terminals.append((args,kwargs))
            return object()

        return SshClient(self.profile,run=run,popen=popen)

    def test_selected_user_drives_local_openssh_without_changing_profile(self):
        client=self.client()
        with patch.dict(os.environ,WSL_DISTRO_NAME='FixtureDistro'):
            result=client.open_login_terminal(user='another.user@example.test')
        self.assertEqual(result['user'],'another.user@example.test')
        self.assertEqual(result['status'],'local-login-terminal-opened')
        args,kwargs=self.terminals[0]
        self.assertEqual(args[0],'wt.exe')
        self.assertEqual(args[args.index('-l')+1],'another.user@example.test')
        socket=args[args.index('-S')+1]
        self.assertNotEqual(socket,self.profile['control_path'])
        self.assertEqual(Path(socket).parent,Path(self.profile['control_path']).parent)
        self.assertIn('StrictHostKeyChecking=ask',args)
        self.assertIn('NumberOfPasswordPrompts=1',args)
        self.assertEqual(kwargs['stdin'],subprocess.DEVNULL)
        self.assertEqual(self.profile,self.original)
        self.assertEqual(client.profile['remote_policy'],self.profile['remote_policy'])
        self.assertNotIn('password',json.dumps(args+list(kwargs)))
        self.assertEqual(client.args()[client.args().index('-l')+1],result['user'])
        self.assertEqual(client.args()[client.args().index('-S')+1],socket)

    def test_each_account_has_a_stable_distinct_socket(self):
        first=self.client();second=self.client()
        first.select_username('alice');second.select_username('alice')
        alice=first.profile['control_path']
        self.assertEqual(alice,second.profile['control_path'])
        second.select_username('bob')
        self.assertNotEqual(alice,second.profile['control_path'])
        second.select_username(self.profile['user'])
        self.assertEqual(second.profile['control_path'],self.profile['control_path'])

    def test_active_other_account_is_not_silently_reused_or_closed(self):
        client=self.client();self.live=True
        with self.assertRaisesRegex(ValueError,'Disconnect'):
            client.open_login_terminal(user='another.user')
        self.assertEqual(self.terminals,[])
        self.assertTrue(all('exit'not in args for args,_ in self.calls))
        self.assertEqual(client.profile,self.original)

    def test_same_account_reuses_authenticated_master(self):
        client=self.client();self.live=True
        result=client.open_login_terminal(user=self.profile['user'])
        self.assertEqual(result['status'],'already-connected')
        self.assertEqual(self.terminals,[])

    def test_invalid_username_does_not_start_any_process(self):
        for value in ('','alice;touch /tmp/anything','alice\nroot','alice user','-oProxyCommand=bad',None,42):
            with self.subTest(value=value):
                client=self.client()
                with self.assertRaisesRegex(ValueError,'username'):
                    client.select_username(value)
        self.assertEqual(self.calls,[])
        self.assertEqual(self.terminals,[])

    def test_authorized_connect_accepts_username_but_never_password_payloads(self):
        client=self.client();console=Console(self.profile,self.root/'console',client=client)
        original_health=console.operation('health',{})
        server=ThreadingHTTPServer(('127.0.0.1',0),console.handler())
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url='http://127.0.0.1:'+str(server.server_port)
        headers={'Content-Type':'application/json','Origin':url,'Authorization':'Bearer '+console.token}

        def request(payload,**changes):
            return urllib.request.Request(url+'/api/connect',data=json.dumps(payload).encode(),headers=dict(headers,**changes))

        try:
            for payload,extra,code in (({'user':'alice','password':'never-accepted'},{},400),
                                       ({'user':'alice'},{'Origin':'https://elsewhere.invalid'},400),
                                       ({'user':'alice'},{'Authorization':'Bearer invalid'},403)):
                with self.subTest(code=code):
                    with self.assertRaises(urllib.error.HTTPError) as error:
                        urllib.request.urlopen(request(payload,**extra))
                    self.assertEqual(error.exception.code,code);error.exception.close()
            self.assertEqual(self.terminals,[])
            with patch.dict(os.environ,WSL_DISTRO_NAME='FixtureDistro'):
                with urllib.request.urlopen(request({'user':'alice'})) as response:
                    self.assertEqual(json.load(response)['user'],'alice')
            connection=console.operation('connection',{})
            self.assertEqual(connection['user'],'alice')
            self.assertEqual(connection['configured_user'],self.original['user'])
            self.assertEqual(original_health,console.operation('health',{}))
            self.assertEqual(self.profile,self.original)
            self.assertEqual(len(self.terminals),1)
            with urllib.request.urlopen(url) as response:
                html=response.read().decode()
            self.assertIn('id="ssh-login-cancel"',html)
            self.assertIn('autocomplete="username"',html)
            self.assertNotIn('type="password"',html)
            with urllib.request.urlopen(url+'/assets/connection.js') as response:
                self.assertIn('api("connect", { user:',response.read().decode())
        finally:
            server.shutdown();server.server_close();thread.join(timeout=3)


if __name__=='__main__':unittest.main()
