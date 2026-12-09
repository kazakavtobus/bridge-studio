import hashlib, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch
from model_setup import fetch, Cancelled, marker_value

class ModelTests(unittest.TestCase):
    def item(self, payload):
        return {'name':'test.gguf','size':len(payload),'sha256':hashlib.sha256(payload).hexdigest(),'url':'https://example.com/model'}
    def test_existing_verified_without_network(self):
        with tempfile.TemporaryDirectory() as root:
            d=Path(root);payload=b'test model';item=self.item(payload)
            (d/item['name']).write_bytes(payload)
            with patch('urllib.request.build_opener') as opener:
                fetch(item,d,lambda *a:None,threading.Event(),opener=opener)
                opener.open.assert_not_called()
    def test_complete_partial_reuse(self):
        with tempfile.TemporaryDirectory() as root:
            d=Path(root);payload=b'test model';item=self.item(payload)
            (d/'test.gguf.part').write_bytes(payload)
            fetch(item,d,lambda *a:None,threading.Event())
            self.assertEqual((d/'test.gguf').read_bytes(),payload)
            self.assertFalse((d/'test.gguf.part').exists())
    def test_cancel_verification(self):
        with tempfile.TemporaryDirectory() as root:
            d=Path(root);payload=b'test';item=self.item(payload);(d/'test.gguf').write_bytes(payload)
            stop=threading.Event();stop.set()
            with self.assertRaises(Cancelled):fetch(item,d,lambda *a:None,stop)
    def test_manifest_marker(self):
        self.assertNotEqual(marker_value([self.item(b'a')]),marker_value([self.item(b'b')]))
    def test_download(self):
        import io
        class Response(io.BytesIO):
            status=200
            headers={}
        with tempfile.TemporaryDirectory() as root:
            d=Path(root);payload=b'test data';item=self.item(payload)
            with patch('urllib.request.build_opener') as opener:
                opener.open.return_value=Response(payload)
                fetch(item,d,lambda *a:None,threading.Event(),opener=opener)
            self.assertEqual((d/'test.gguf').read_bytes(),payload)
    def test_resume(self):
        import io
        class Response(io.BytesIO):
            status=206
            headers={'Content-Range':'bytes 4-8/9'}
        with tempfile.TemporaryDirectory() as root:
            d=Path(root);payload=b'test data';item=self.item(payload)
            (d/'test.gguf.part').write_bytes(payload[:4])
            with patch('urllib.request.build_opener') as opener:
                opener.open.return_value=Response(payload[4:])
                fetch(item,d,lambda *a:None,threading.Event(),opener=opener)
                self.assertEqual(opener.open.call_args.args[0].get_header('Range'),'bytes=4-')
            self.assertEqual((d/'test.gguf').read_bytes(),payload)
