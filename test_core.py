import json
from unittest import TestCase, main
from unittest.mock import patch
import numpy as np
from core import Translator, Segmenter, profile, put_latest, segment_expired
import queue
import threading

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
        url=f'https://github.com/{REPO}/releases/download/v0.7.0/Bridge-Setup-0.7.0.exe'
        self.assertEqual(parse_release({'tag_name':'v0.7.0','assets':[{'name':'Bridge-Setup-0.7.0.exe','browser_download_url':url}]})['url'],url)
        self.assertEqual(parse_release({'tag_name':'v0.5.0'}),{})
        self.assertEqual(parse_release({'tag_name':'v0.7.0','prerelease':True}),{})
        with self.assertRaises(RuntimeError):parse_release({'tag_name':'v0.7.0','assets':[{'name':'Bridge-Setup-0.7.0.exe','browser_download_url':'https://example.com/evil.exe'}]})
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
    def test_profiles(self):
        self.assertLess(profile('fast')['max_sec'],profile('balanced')['max_sec'])
        self.assertLess(profile('balanced')['silence'],profile('quality')['silence'])
        seg=Segmenter(1000,threshold=.007,min_sec=.3,max_sec=2.4,silence=.3)
        for _ in range(10):self.assertIsNone(seg.push(np.full(100,.05,dtype=np.float32)))
        for _ in range(2):self.assertIsNone(seg.push(np.zeros(100,dtype=np.float32)))
        self.assertIsNotNone(seg.push(np.zeros(100,dtype=np.float32)))
    def test_stale_segments(self):
        self.assertFalse(segment_expired(10,'fast',13))
        self.assertTrue(segment_expired(10,'fast',14))
        self.assertFalse(segment_expired(10,'quality',14))
    def test_latest_queue(self):
        q=queue.Queue(maxsize=2)
        self.assertFalse(put_latest(q,1));self.assertFalse(put_latest(q,2))
        self.assertTrue(put_latest(q,3));self.assertEqual([q.get_nowait(),q.get_nowait()],[2,3])
    def test_stream_and_cancel(self):
        class Stream(FakeResponse):
            def __iter__(self):
                for value in ('Привет, ','как дела?'):
                    yield ('data: '+json.dumps({'choices':[{'delta':{'content':value}}]},ensure_ascii=False)+'\n').encode()
                yield b'data: [DONE]\n'
        t=Translator();partials=[];stop=threading.Event()
        with patch('core.endpoint',return_value=('http://127.0.0.1:12345/v1/chat/completions',{})),patch.object(t.opener,'open',return_value=Stream()) as call:
            self.assertEqual(t.translate('Hello','ru','voice','en','fast',partials.append,stop),'Привет, как дела?')
            self.assertTrue(partials)
            data=json.loads(call.call_args.args[0].data)
            self.assertTrue(data['stream']);self.assertEqual(json.loads(data['messages'][1]['content'])['previous_source_and_translations'],[])
            stop.set();self.assertEqual(t.translate('Hi','ru','voice','en','fast',partials.append,stop),'')
            self.assertEqual(call.call_count,1)
if __name__=='__main__':main()
