"""User-initiated updates from the official GitHub release, checksum verified."""
import json,re,urllib.request,urllib.error,hashlib,os,sys,subprocess,tempfile,shutil,time
from pathlib import Path
VERSION='0.7.5'
REPO='kazakavtobus/bridge-studio'
def version_tuple(s):
    m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)',s)
    if not m:raise ValueError('Invalid version')
    return tuple(map(int,m.groups()))
def parse_release(data):
    tag=data.get('tag_name','')
    if data.get('draft') or data.get('prerelease') or version_tuple(tag)<=version_tuple(VERSION):return {}
    name='Bridge-Setup-'+tag.removeprefix('v')+'.exe'
    expected=f'https://github.com/{REPO}/releases/download/{tag}/{name}'
    assets={a.get('name'):a for a in data.get('assets',[])}
    asset=assets.get(name,{})
    if asset.get('browser_download_url')!=expected:raise RuntimeError('Release installer is not available.')
    checksum=assets.get(name+'.sha256',{})
    return {'version':tag,'url':expected,'checksum_url':expected+'.sha256' if checksum.get('browser_download_url')==expected+'.sha256' else None,'size':asset.get('size',0)}
def request(url):
    return urllib.request.Request(url,headers={'User-Agent':'Bridge-Studio/'+VERSION})
def check_release():
    url=f'https://api.github.com/repos/{REPO}/releases/latest'
    try:
        with urllib.request.urlopen(request(url),timeout=10) as r:return parse_release(json.load(r))
    except urllib.error.HTTPError as e:
        if e.code==404:raise RuntimeError('No public GitHub release published yet.') from e
        raise
def download_update(info,progress):
    tag=info['version'];name='Bridge-Setup-'+tag.removeprefix('v')+'.exe';expected=f'https://github.com/{REPO}/releases/download/{tag}/{name}'
    if version_tuple(tag)<=version_tuple(VERSION) or info['url']!=expected or info.get('checksum_url')!=expected+'.sha256':raise RuntimeError('Verified update metadata unavailable.')
    with urllib.request.urlopen(request(info['checksum_url']),timeout=30) as r:
        raw=r.read(1024).decode('utf-8-sig').strip().split()
    if len(raw)!=2 or not re.fullmatch('[a-fA-F0-9]{64}',raw[0]) or raw[1].lstrip('*')!=name:raise RuntimeError('Invalid release checksum.')
    folder=Path(tempfile.mkdtemp(prefix='bridge-update-'));dest=folder/name
    try:
        digest=hashlib.sha256();count=0
        with urllib.request.urlopen(request(expected),timeout=60) as r,dest.open('wb') as out:
            size=int(info.get('size') or r.headers.get('Content-Length') or 0)
            if size and shutil.disk_usage(folder).free<size+256*1024*1024:raise RuntimeError('Not enough free space for update.')
            while True:
                block=r.read(1024*1024)
                if not block:break
                count+=len(block);digest.update(block);out.write(block)
                progress(min(99,round(count*100/size)) if size else 0)
        if (size and count!=size) or digest.hexdigest()!=raw[0].lower():raise RuntimeError('Update checksum mismatch.')
        progress(100);return dest
    except Exception:
        shutil.rmtree(folder,ignore_errors=True);raise
def update_result():
    state=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'DiscordBridge'/'update-result.txt'
    try:
        value=state.read_text(encoding='utf-8').strip();state.unlink();return value
    except OSError:return None

def launch_update(installer,probe=None):
    if not getattr(sys,'frozen',False):raise RuntimeError('In-app update requires the installed application.')
    from runtime import asset_path
    installer=Path(installer).resolve()
    if not installer.is_file():raise RuntimeError('Downloaded installer missing.')
    helper=asset_path('bridge-updater.exe')
    if not helper.is_file():raise RuntimeError('Bundled updater missing.')
    work=Path(tempfile.mkdtemp(prefix='bridge-helper-'));exe=work/'bridge-updater.exe';shutil.copy2(helper,exe)
    state=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'DiscordBridge'/'update-result.txt';state.parent.mkdir(parents=True,exist_ok=True)
    state.unlink(missing_ok=True);ready=work/'ready.txt'
    proc=subprocess.Popen([str(exe),str(installer),str(Path(sys.executable).resolve()),str(os.getpid()),str(state),str(ready),str(probe or '-')],cwd=work,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        if ready.is_file():
            msg=ready.read_text(encoding='utf-8').strip()
            if msg=='ready':return
            if msg.startswith('error:'):raise RuntimeError(msg)
        if proc.poll() is not None:raise RuntimeError(f'Updater exited ({proc.returncode}).')
        time.sleep(.04)
    proc.terminate();raise RuntimeError('Updater did not acknowledge launch.')
