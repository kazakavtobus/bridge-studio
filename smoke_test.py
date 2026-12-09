"""CI: load real local models and translate both directions."""
import os
os.environ['BRIDGE_CPU_ONLY']='1'
from runtime import whisper_path, stop_engine
from core import Translator
from fast_mt import self_test
from faster_whisper import WhisperModel
def run():
    self_test()
    model=WhisperModel(whisper_path(),local_files_only=True,device='cpu',compute_type='int8',cpu_threads=2)
    assert model is not None
    t=Translator()
    try:
        partials=[]
        a=t.translate('Hello, how are you?','ru',channel='voice',source='en',mode='fast',on_partial=partials.append)
        b=t.translate('Привет, как дела?','en',source='ru')
        assert any('\u0400'<=c<='\u04ff' for c in a),a
        assert b and any('a'<=c.lower()<='z' for c in b) and not any('\u0400'<=c<='\u04ff' for c in b),b
        print('Translation checks passed (RU and EN).')
    finally:stop_engine()
if __name__=='__main__':run()
