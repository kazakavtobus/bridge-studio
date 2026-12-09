import json
from unittest import TestCase, main
from unittest.mock import patch
import numpy as np
from core import Translator, Segmenter

class FakeResponse:
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self):return json.dumps({'choices':[{'message':{'content':'Бро, заходишь?'}}]}).encode()

class Tests(TestCase):
    def test_translate_request_and_history(self):
        t=Translator()
        with patch('core.endpoint',return_value=('http://127.0.0.1:12345/v1/chat/completions',{'Content-Type':'application/json'})), patch.object(t.opener,'open',return_value=FakeResponse()) as call:
            self.assertEqual(t.translate('Bro, are you hopping on?','ru'),'Бро, заходишь?')
            req=call.call_args.args[0]
            self.assertEqual(req.full_url,'http://127.0.0.1:12345/v1/chat/completions')
            data=json.loads(req.data)
            self.assertEqual(data['model'],'qwen2.5:7b')
            self.assertFalse(data['stream'])
            t.translate('What about tomorrow?','ru')
            request=json.loads(call.call_args.args[0].data)
            source=json.loads(request['messages'][1]['content'])
            self.assertEqual(source['previous_source_and_translations'][0][0],'Bro, are you hopping on?')
    def test_empty_translation(self):self.assertEqual(Translator().translate('  ','ru'),'')
    def test_bad_language(self):
        with self.assertRaises(ValueError):Translator().translate('hello','fr')
    def test_explicit_source(self):
        t=Translator()
        with patch('core.endpoint',return_value=('http://127.0.0.1:12345/v1/chat/completions',{'Content-Type':'application/json'})), patch.object(t.opener,'open',return_value=FakeResponse()) as call:
            t.translate('Привет','en','voice','ru')
            data=json.loads(call.call_args.args[0].data)
            self.assertIn('from Russian into natural conversational English',data['messages'][0]['content'])
            self.assertEqual(t.translate('Hello','en','voice','en'),'Hello')
            self.assertEqual(call.call_count,1)
    def test_release(self):
        from release import REPO,parse_release
        url=f'https://github.com/{REPO}/releases/download/v0.6.0/Bridge-Setup-0.6.0.exe'
        self.assertEqual(parse_release({'tag_name':'v0.6.0','assets':[{'name':'Bridge-Setup-0.6.0.exe','browser_download_url':url}]})['url'],url)
        self.assertEqual(parse_release({'tag_name':'v0.5.0'}),{})
        self.assertEqual(parse_release({'tag_name':'v0.6.0','prerelease':True}),{})
        with self.assertRaises(RuntimeError):parse_release({'tag_name':'v0.6.0','assets':[{'name':'Bridge-Setup-0.6.0.exe','browser_download_url':'https://example.com/evil.exe'}]})
    def test_segmentation(self):
        seg=Segmenter(1000)
        for _ in range(3):self.assertIsNone(seg.push(np.zeros(100,dtype=np.float32)))
        for _ in range(10):self.assertIsNone(seg.push(np.full(100,.05,dtype=np.float32)))
        for _ in range(5):self.assertIsNone(seg.push(np.zeros(100,dtype=np.float32)))
        out=seg.push(np.zeros(100,dtype=np.float32));self.assertEqual(len(out),1900)
    def test_silence(self):
        seg=Segmenter(1000)
        for _ in range(100):self.assertIsNone(seg.push(np.zeros(100,dtype=np.float32)))
    def test_maximum_segment(self):
        seg=Segmenter(1000,max_sec=1.0)
        for _ in range(9):self.assertIsNone(seg.push(np.ones(100,dtype=np.float32)*.05))
        self.assertEqual(len(seg.push(np.ones(100,dtype=np.float32)*.05)),1000)
if __name__=='__main__':main()
