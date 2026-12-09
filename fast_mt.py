"""Offline INT8 OPUS-MT translation; no Python ML framework or server at runtime."""
import os
import threading
from runtime import asset_path

class FastTranslator:
    def __init__(self):
        self.lock=threading.Lock()
        self.models={}
    def _load(self,source,target):
        key=(source,target)
        if key in self.models:return self.models[key]
        if key not in (('en','ru'),('ru','en')):raise ValueError('Unsupported OPUS language pair')
        import ctranslate2
        import sentencepiece as spm
        root=asset_path('models/opus-'+source+'-'+target)
        if not (root/'model.bin').is_file():raise RuntimeError('OPUS model missing. Reinstall Bridge Studio.')
        translator=ctranslate2.Translator(str(root),device='cpu',compute_type='int8',inter_threads=1,intra_threads=max(1,min(3,(os.cpu_count() or 4)//4)))
        src=spm.SentencePieceProcessor(model_file=str(root/'source.spm'))
        dst=spm.SentencePieceProcessor(model_file=str(root/'target.spm'))
        self.models[key]=(translator,src,dst)
        return self.models[key]
    def translate(self,text,target,source=None,beam=1):
        text=text.strip()
        if not text:return ''
        if target not in ('en','ru'):raise ValueError('Unsupported target language')
        source=source or ('en' if target=='ru' else 'ru')
        if source==target:return text
        with self.lock:
            engine,src,dst=self._load(source,target)
            tokens=src.encode(text,out_type=str)+['</s>']
            result=engine.translate_batch([tokens],beam_size=beam,max_decoding_length=128,max_input_length=256)[0].hypotheses[0]
            result=dst.decode([t for t in result if t not in ('</s>','<pad>')]).strip()
            if not result:raise RuntimeError('OPUS returned an empty translation')
            return result
    def warmup(self,source,target,beam=1):
        if source==target:return
        source=source or ('en' if target=='ru' else 'ru')
        self.translate('Hello.' if source=='en' else 'Привет.',target,source,beam)

def self_test():
    import time
    t=FastTranslator()
    for source,target,text in [('en','ru','Hello, how are you today?'),('ru','en','Привет, как твои дела?')]:
        t.warmup(source,target)
        started=time.perf_counter()
        out=t.translate(text,target,source,beam=2)
        assert out and out!=text,out
        if target=='ru':assert any('\u0400'<=c<='\u04ff' for c in out),out
        else:assert any('a'<=c.lower()<='z' for c in out) and not any('\u0400'<=c<='\u04ff' for c in out),out
        print(f'OPUS {source}->{target}: {(time.perf_counter()-started)*1000:.0f} ms')
    return 0
