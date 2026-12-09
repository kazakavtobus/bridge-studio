"""User-initiated updates from the official GitHub release, checksum verified."""
import json,re,urllib.request,urllib.error,hashlib,os,sys,subprocess,tempfile,base64,shutil
from pathlib import Path
VERSION='0.7.1'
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
def launch_update(installer):
    if not getattr(sys,'frozen',False):raise RuntimeError('In-app update requires the installed application.')
    # The independent OS process waits for Bridge to exit before replacing its binaries.
    quote=lambda s:"'"+str(s).replace("'","''")+"'"
    path=quote(installer);app=quote(sys.executable);log=quote(Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'DiscordBridge'/'update.log')
    script=f"""$ErrorActionPreference='Stop'
$installer={path}
$app={app}
$log={log}
try {{
  Wait-Process -Id {os.getpid()} -Timeout 45 -ErrorAction SilentlyContinue
  if (Get-Process -Id {os.getpid()} -ErrorAction SilentlyContinue) {{ throw 'Bridge did not close' }}
  $p=Start-Process -FilePath $installer -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/CLOSEAPPLICATIONS','/LOG="'+$log+'"') -Wait -PassThru
  if ($p.ExitCode -ne 0) {{ throw ('Installer exit '+$p.ExitCode) }}
  Remove-Item -LiteralPath $installer -Force
  Remove-Item -LiteralPath (Split-Path $installer) -ErrorAction SilentlyContinue
}} catch {{ Add-Content -LiteralPath $log -Value $_.Exception.Message }}
if (Test-Path -LiteralPath $app) {{ Start-Process -FilePath $app }}
"""
    encoded=base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    exe=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    subprocess.Popen([str(exe),'-NoProfile','-NonInteractive','-WindowStyle','Hidden','-EncodedCommand',encoded],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'DETACHED_PROCESS',0),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
