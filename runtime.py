"""Start the local translation engine on demand, without a console."""
import json, logging, os, shutil, subprocess, sys, threading, time, urllib.request
from pathlib import Path
LOCK=threading.Lock()
HTTP=urllib.request.build_opener(urllib.request.ProxyHandler({}))
BASE='http://127.0.0.1:11434'
def asset_path(name):return Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'assets'/name
def configure_logging():
    p=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'DiscordBridge';p.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(filename=p/'bridge.log',level=logging.WARNING,encoding='utf-8')
    def hook(t,v,tb):logging.error('Unhandled error',exc_info=(t,v,tb))
    sys.excepthook=hook
    if sys.stdout is None:sys.stdout=open(os.devnull,'w')
    if sys.stderr is None:sys.stderr=open(os.devnull,'w')
def tags():
    with HTTP.open(BASE+'/api/tags',timeout=2) as r:return json.load(r)['models']
def ensure_ollama():
    with LOCK:
        try:tags();return
        except OSError:pass
        exe=shutil.which('ollama') or str(Path(os.environ.get('LOCALAPPDATA',''))/'Programs'/'Ollama'/'ollama.exe')
        if not Path(exe).is_file():raise RuntimeError('Install Ollama from ollama.com/download/windows, then try again.')
        subprocess.Popen([exe,'serve'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        for _ in range(40):
            try:tags();return
            except OSError:time.sleep(.5)
        raise RuntimeError('Ollama did not start.')
def require_model(model):
    ensure_ollama()
    if not any(x.get('name')==model or x.get('model')==model for x in tags()):raise RuntimeError('Model not downloaded. Open Settings → Download model.')
def pull_model(model,notify):
    if model not in ('qwen2.5:7b','qwen2.5:3b'):raise ValueError('Unknown model')
    if any(x.get('name')==model or x.get('model')==model for x in tags()):return
    req=urllib.request.Request(BASE+'/api/pull',data=json.dumps({'model':model,'stream':True}).encode(),headers={'Content-Type':'application/json'})
    with HTTP.open(req,timeout=180) as r:
        success=False
        for line in r:
            x=json.loads(line)
            if 'error' in x:raise RuntimeError(x['error'])
            total=x.get('total',0);done=x.get('completed',0);status=x.get('status','')
            if status=='success':success=True
            notify(f'{status} {done/total:.0%}' if total else status)
        if not success:raise RuntimeError('Model download incomplete.')
