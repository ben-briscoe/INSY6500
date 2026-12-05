"""Close only the configured SSH master; campaign lifetime is independent."""
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from cameo_glue_bridge.console import Console
from cameo_glue_bridge.transport import SshClient
from test_bridge import fixture


class DisconnectTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        _,self.campaign,self.profile=fixture(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def runner(self,*,connected=True,exit_failure=False,acknowledge_without_closing=False,vanish_during_exit=False):
        state=dict(connected=connected,other_connection=True,calls=[])

        def run(args,**kwargs):
            state['calls'].append((args,kwargs))
            self.assertEqual(args[0],'ssh')
            self.assertEqual(args[args.index('-S')+1],self.profile['control_path'])
            self.assertEqual(args[args.index('-l')+1],self.profile['user'])
            self.assertEqual(args[-1],self.profile['host'])
            self.assertEqual(args.index(self.profile['host']),len(args)-1)
            self.assertIn('BatchMode=yes',args)
            self.assertIn('ControlMaster=no',args)
            self.assertEqual(kwargs.get('stdin'),subprocess.DEVNULL)
            operation=args[args.index('-O')+1]
            self.assertIn(operation,('check','exit'))
            if operation=='check':
                code=0 if state['connected'] else 255
            elif vanish_during_exit:
                state['connected']=False
                code=255
            elif exit_failure:
                code=255
            else:
                code=0 if state['connected'] else 255
                if not acknowledge_without_closing:
                    state['connected']=False
            return subprocess.CompletedProcess(args,code,'','master close failed' if code else '')

        return state,run

    def test_disconnect_closes_only_configured_master_and_is_idempotent(self):
        state,run=self.runner()
        client=SshClient(self.profile,run=run)
        result=client.disconnect()
        self.assertFalse(result['connected'])
        self.assertFalse(state['connected'])
        self.assertTrue(state['other_connection'])
        self.assertFalse(client.disconnect()['connected'])
        self.assertEqual(sum(args[args.index('-O')+1]=='exit' for args,_ in state['calls']),1)
        self.assertFalse(any('scancel'in args or 'sbatch'in args for args,_ in state['calls']))

    def test_already_disconnected_never_opens_a_new_session(self):
        state,run=self.runner(connected=False)
        result=SshClient(self.profile,run=run).disconnect()
        self.assertFalse(result['connected'])
        self.assertFalse(any(args[args.index('-O')+1]=='exit' for args,_ in state['calls']))

    def test_failed_close_does_not_report_success_while_master_remains_live(self):
        state,run=self.runner(exit_failure=True)
        with self.assertRaises(RuntimeError):
            SshClient(self.profile,run=run).disconnect()
        self.assertTrue(state['connected'])

    def test_successful_exit_reply_requires_observed_disconnection(self):
        _,run=self.runner(acknowledge_without_closing=True)
        with self.assertRaises(RuntimeError):
            SshClient(self.profile,run=run).disconnect()

    def test_master_disappearing_during_close_is_already_disconnected(self):
        state,run=self.runner(vanish_during_exit=True)
        self.assertFalse(SshClient(self.profile,run=run).disconnect()['connected'])
        self.assertFalse(state['connected'])

    def test_console_disconnect_requires_authorized_same_origin_post(self):
        class Client:
            def __init__(self):
                self.live=True
                self.disconnect_calls=0
                self.remote_calls=[]

            def connected(self):
                return self.live

            def disconnect(self):
                self.disconnect_calls+=1
                self.live=False
                return dict(status='disconnected',connected=False)

            def invoke(self,*args,**kwargs):
                self.remote_calls.append((args,kwargs))
                raise AssertionError('Disconnect must not invoke the campaign catalog or scheduler')

        client=Client()
        console=Console(self.profile,self.root/'console',client=client)
        server=ThreadingHTTPServer(('127.0.0.1',0),console.handler())
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        url='http://127.0.0.1:'+str(server.server_port)

        def post(*,token=True,origin=url):
            headers={'Content-Type':'application/json','Origin':origin}
            if token:headers['Authorization']='Bearer '+console.token
            return urllib.request.Request(url+'/api/disconnect',data=b'{}',headers=headers)

        try:
            with urllib.request.urlopen(url) as response:
                self.assertIn('Close SSH connection',response.read().decode())
            for request,code in (
                (urllib.request.Request(url+'/api/disconnect',headers={'Authorization':'Bearer '+console.token}),400),
                (post(token=False),403),
                (post(origin='https://unrelated.invalid'),400),
            ):
                with self.subTest(code=code,method=request.get_method()):
                    with self.assertRaises(urllib.error.HTTPError) as error:
                        urllib.request.urlopen(request)
                    self.assertEqual(error.exception.code,code)
                    error.exception.close()
            self.assertEqual(client.disconnect_calls,0)
            with urllib.request.urlopen(post()) as response:
                self.assertFalse(json.load(response)['connected'])
            request=urllib.request.Request(url+'/api/connection',headers={'Authorization':'Bearer '+console.token})
            with urllib.request.urlopen(request) as response:
                self.assertFalse(json.load(response)['connected'])
            self.assertEqual(client.disconnect_calls,1)
            self.assertEqual(client.remote_calls,[])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__=='__main__':
    unittest.main()
