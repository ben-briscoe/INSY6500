"""Local socket recovery only; no SSH process or remote connection is launched."""
import errno
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
import unittest
from unittest.mock import Mock,patch

from cameo_glue_bridge.transport import SshClient
from test_bridge import fixture


@unittest.skipUnless(os.name=='posix','Unix control socket ownership is POSIX-specific')
class LoginSocketTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        _,_,self.profile=fixture(self.root)
        self.path=Path(self.profile['control_path'])
        self.run=Mock(return_value=subprocess.CompletedProcess([],255,'','No master'))
        self.popen=Mock()
        self.client=SshClient(self.profile,run=self.run,popen=self.popen)
        self.environment=patch.dict(os.environ,{'WSL_DISTRO_NAME':'TestLinux'})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def old_socket(self,*,listening=False):
        server=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        server.bind(str(self.path))
        if listening:
            server.listen(1)
            self.addCleanup(server.close)
        else:server.close()
        old=time.time()-60
        os.utime(self.path,(old,old))
        return server

    def test_missing_socket_opens_one_bounded_native_prompt_with_default_authentication(self):
        result=self.client.open_login_terminal()
        self.assertEqual(result['status'],'local-login-terminal-opened')
        self.popen.assert_called_once()
        args=self.popen.call_args.args[0]
        self.assertEqual(args[:5],['wt.exe','new-tab','--title','Glue cluster login','wsl.exe'])
        for option in ('ConnectTimeout=10','ConnectionAttempts=1','NumberOfPasswordPrompts=1'):
            self.assertIn(option,args)
        self.assertNotIn('PreferredAuthentications=password',args)
        self.assertNotIn('PubkeyAuthentication=no',args)
        self.assertEqual(args[args.index('-S')+1],str(self.path))
        self.assertEqual(args[-1],self.profile['host'])
        self.assertEqual(self.popen.call_args.kwargs['stdin'],subprocess.DEVNULL)

    def test_old_owned_disconnected_socket_is_removed_before_opening_prompt(self):
        self.old_socket()
        def launch(*args,**kwargs):
            self.assertFalse(self.path.exists())
        self.popen.side_effect=launch
        self.client.open_login_terminal()
        self.popen.assert_called_once()

    def test_connected_master_is_reused_without_touching_socket(self):
        self.old_socket(listening=True)
        original=self.path.lstat()
        self.run.return_value=subprocess.CompletedProcess([],0,'Master running','')
        result=self.client.open_login_terminal()
        self.assertEqual(result['status'],'already-connected')
        self.assertEqual(self.path.lstat().st_ino,original.st_ino)
        self.popen.assert_not_called()

    def test_recent_socket_is_protected_even_if_mux_check_fails(self):
        self.old_socket()
        os.utime(self.path,None)
        with self.assertRaisesRegex(ValueError,'recent'):
            self.client.open_login_terminal()
        self.assertTrue(self.path.exists())
        self.popen.assert_not_called()

    def test_foreign_owned_socket_is_not_removed(self):
        self.old_socket()
        with patch('cameo_glue_bridge.transport.os.getuid',return_value=os.getuid()+1):
            with self.assertRaisesRegex(ValueError,'owned Unix socket'):
                self.client.open_login_terminal()
        self.assertTrue(self.path.exists())
        self.popen.assert_not_called()

    def test_non_socket_control_path_is_not_removed(self):
        self.path.write_bytes(b'keep this file')
        with self.assertRaisesRegex(ValueError,'owned Unix socket'):
            self.client.open_login_terminal()
        self.assertEqual(self.path.read_bytes(),b'keep this file')
        self.popen.assert_not_called()

    def test_symlink_substituted_after_profile_validation_is_not_followed(self):
        target=self.root/'keep'
        target.write_bytes(b'keep this file')
        self.path.symlink_to(target)
        with self.assertRaisesRegex(ValueError,'owned Unix socket'):
            self.client.open_login_terminal()
        self.assertTrue(self.path.is_symlink())
        self.assertEqual(target.read_bytes(),b'keep this file')
        self.popen.assert_not_called()

    def test_listening_socket_is_protected_despite_failed_mux_check(self):
        self.old_socket(listening=True)
        with self.assertRaisesRegex(ValueError,'still accepts connections'):
            self.client.open_login_terminal()
        self.assertTrue(self.path.exists())
        self.popen.assert_not_called()

    def test_inconclusive_local_probe_does_not_remove_socket(self):
        self.old_socket()
        with patch('cameo_glue_bridge.transport.socketlib.socket') as create:
            create.return_value.__enter__.return_value.connect.side_effect=PermissionError(errno.EACCES,'Denied')
            with self.assertRaisesRegex(ValueError,'Could not confirm'):
                self.client.open_login_terminal()
        self.assertTrue(self.path.exists())
        self.popen.assert_not_called()

    def test_path_replaced_during_probe_is_left_unchanged(self):
        self.old_socket()
        def replaced(_):
            self.path.unlink()
            self.path.write_bytes(b'replacement must survive')
            raise ConnectionRefusedError(errno.ECONNREFUSED,'No listener')
        with patch('cameo_glue_bridge.transport.socketlib.socket') as create:
            create.return_value.__enter__.return_value.connect.side_effect=replaced
            with self.assertRaisesRegex(ValueError,'changed while checking'):
                self.client.open_login_terminal()
        self.assertEqual(self.path.read_bytes(),b'replacement must survive')
        self.popen.assert_not_called()


if __name__=='__main__':
    unittest.main()
