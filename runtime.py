"""Bundled local inference engine; no separate Ollama installation."""
import atexit, json, logging, os, secrets, socket, subprocess, sys, threading, time, urllib.request
from pathlib import Path
LOCK=threading.Lock()
HTTP=urllib.request.build_opener(urllib.request.ProxyHandler({}))
MODEL='qwen2.5:7b'
PROC=None
BASE=None
KEY=None
BACKEND=None
MODEL_FILE='qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf'
def asset_path(name):
    return Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'assets'/name
def install_root():
    return Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).parent
def configure_logging():
    p=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'DiscordBridge';p.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(filename=p/'bridge.log',level=logging.WARNING,encoding='utf-8')
    sys.excepthook=lambda t,v,tb:logging.error('Unhandled error',exc_info=(t,v,tb))
    if sys.stdout is None:sys.stdout=open(os.devnull,'w')
    if sys.stderr is None:sys.stderr=open(os.devnull,'w')
def whisper_path():
    p=asset_path('models/whisper-small')
    if not all((p/x).is_file() for x in ('model.bin','config.json','tokenizer.json','vocabulary.txt')):
        raise RuntimeError('Whisper model missing. Reinstall Bridge Studio.')
    return str(p)
def stop_engine():
    global PROC,BACKEND
    BACKEND=None
    if PROC is not None:
        if PROC.poll() is None:
            PROC.terminate()
            try:PROC.wait(timeout=3)
            except subprocess.TimeoutExpired:PROC.kill()
        PROC=None
atexit.register(stop_engine)
def ready():
    req=urllib.request.Request(BASE+'/health',headers={'Authorization':'Bearer '+KEY})
    try:
        with HTTP.open(req,timeout=1) as r:return r.status==200
    except OSError:return False
def ensure_engine():
    global PROC,BASE,KEY,BACKEND
    with LOCK:
        if PROC is not None and PROC.poll() is None and BACKEND:return
        stop_engine()
        model=install_root()/'models'/'qwen'/MODEL_FILE
        if not model.is_file() or not model.with_name(MODEL_FILE.replace('00001','00002')).is_file():
            raise RuntimeError('Translation model missing. Reinstall Bridge Studio.')
        # Prefer GPU when the installed Vulkan runtime works; fall back to CPU.
        for mode,layers in [('vulkan','99'),('cpu','0')]:
            if mode=='vulkan' and os.environ.get('BRIDGE_CPU_ONLY')=='1':continue
            engine=asset_path('engine/'+mode+'/llama-server.exe')
            if not engine.is_file():continue
            with socket.socket() as s:
                s.bind(('127.0.0.1',0));port=s.getsockname()[1]
            BASE=f'http://127.0.0.1:{port}';KEY=secrets.token_urlsafe(32)
            try:
                PROC=subprocess.Popen([str(engine),'-m',str(model),'--host','127.0.0.1','--port',str(port),'--api-key',KEY,'-c','4096','-t',str(max(2,min(6,(os.cpu_count() or 4)//2))),'-ngl',layers,'--parallel','1','--alias',MODEL],cwd=str(engine.parent),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                for _ in range(120):
                    if PROC.poll() is not None:break
                    if ready():
                        BACKEND=mode
                        return
                    time.sleep(.5)
            except OSError:logging.exception('Engine startup failed: %s',mode)
            stop_engine()
        raise RuntimeError('Local engine failed to start. Check available RAM and GPU drivers.')
def endpoint():
    ensure_engine()
    return BASE+'/v1/chat/completions', {'Content-Type':'application/json','Authorization':'Bearer '+KEY}
def require_model(model):
    ensure_engine()
def pull_model(model,notify):
    ensure_engine();notify('Model ready')

def engine_backend():
    return BACKEND if PROC is not None and PROC.poll() is None else None

# Keep DLL-directory handles alive for CT2's lazy CUDA dependency loading.
_CUDA_DIRS=[]
def configure_cuda():
    if sys.platform!='win32':return
    p=asset_path('cuda')
    if not p.is_dir():return
    if not _CUDA_DIRS:
        _CUDA_DIRS.append(os.add_dll_directory(str(p)))
        os.environ['PATH']=str(p)+os.pathsep+os.environ.get('PATH','')
