"""Only allowlisted public UI assets can be served without session data access."""
from http.server import ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

from cameo_glue_bridge.console import Console
from test_layout_pipeline import fixture


class ConsoleAssetTest(unittest.TestCase):
    def test_public_static_routes_csp_mime_and_private_api_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);_,_,profile=fixture(root);console=Console(profile,root/'console')
            def asset(name):return (b'body{color:white}', 'text/css') if name=='theme.css' else None
            with patch('cameo_glue_bridge.console.console_ui.load_asset',side_effect=asset,create=True) as lookup:
                server=ThreadingHTTPServer(('127.0.0.1',0),console.handler())
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                base='http://127.0.0.1:'+str(server.server_port)
                try:
                    with urllib.request.urlopen(base+'/assets/theme.css') as response:
                        self.assertEqual(response.read(),b'body{color:white}')
                        self.assertTrue(response.headers['Content-Type'].startswith('text/css'))
                        self.assertIn("script-src 'self' 'nonce-",response.headers['Content-Security-Policy'])
                        self.assertEqual(response.headers['Cache-Control'],'no-store')
                    calls=lookup.call_count
                    for path in ('../deployment.json','%2e%2e%2fsettings.properties','nested/theme.css','unknown.js'):
                        with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(base+'/assets/'+path)
                        self.assertEqual(error.exception.code,404);error.exception.close()
                    self.assertEqual(lookup.call_count,calls+1)
                    with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(base+'/api/catalog')
                    self.assertEqual(error.exception.code,403);error.exception.close()
                    request=urllib.request.Request(base+'/assets/theme.css',headers={'Host':'other.test'})
                    with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(request)
                    self.assertEqual(error.exception.code,403);error.exception.close()
                finally:server.shutdown();server.server_close();thread.join(timeout=3)


if __name__=='__main__':unittest.main()
