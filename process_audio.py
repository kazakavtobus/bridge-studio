"""Capture one executable tree; never fall back to all-system sound."""
import os,sys,subprocess,threading,logging
import psutil
from runtime import asset_path
RATE=44100
def supported():
    return sys.platform=='win32' and sys.getwindowsversion().build>=20348 and asset_path('bridge-capture.exe').is_file()
def _processes():
    result={}
    for p in psutil.process_iter(['pid','ppid','name','create_time']):
        try:
            a=p.info
            if a['name'] and a['pid']!=os.getpid():result[a['pid']]=a
        except (psutil.Error,KeyError):pass
    return result
def applications():
    if not supported():return []
    names={a['name'].lower():a['name'] for a in _processes().values() if a['name'].lower().endswith('.exe') and a['name'].lower() not in ('bridge.exe','bridge-capture.exe','system','svchost.exe','runtimebroker.exe','conhost.exe')}
    return sorted(names.items(),key=lambda x:(0 if x[0] in ('discord.exe','discordcanary.exe','discordptb.exe') else 1,x[0]))
def root_pid(name):
    allp=_processes();matches=[a for a in allp.values() if a['name'].lower()==name.lower()]
    roots=[a for a in matches if allp.get(a['ppid'],{}).get('name','').lower()!=name.lower()]
    if not roots:return None
    return min(roots,key=lambda a:(a.get('create_time') or 0,a['pid']))['pid']
def capture(name,stop,on_data,on_status):
    if not supported():raise RuntimeError('Application capture requires Windows build 20348+ and Bridge capture helper.')
    while not stop.is_set():
        pid=root_pid(name)
        if pid is None:
            on_status(False);stop.wait(1);continue
        p=subprocess.Popen([str(asset_path('bridge-capture.exe')),str(pid),str(os.getpid())],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        done=threading.Event()
        def cancel():
            while not done.wait(.1):
                if stop.is_set():
                    try:p.terminate()
                    except OSError:pass
                    return
        threading.Thread(target=cancel,daemon=True).start()
        try:
            if p.stdout.read(4)!=b'BRDG':
                if stop.is_set():return
                if root_pid(name)!=pid:continue
                raise RuntimeError('Windows process audio activation failed; check Windows version and selected application.')
            on_status(True)
            while not stop.is_set():
                data=p.stdout.read(8820)
                if not data:break
                data=data[:len(data)//4*4]
                if data:on_data(data)
            if not stop.is_set() and root_pid(name)==pid and p.poll() not in (0,None):
                raise RuntimeError('Selected application audio stream failed.')
        finally:
            done.set()
            if p.poll() is None:p.terminate()
            p.wait(timeout=5);p.stdout.close()
        if not stop.is_set():stop.wait(.5)
