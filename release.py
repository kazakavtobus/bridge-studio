"""Check stable GitHub releases; never silently execute downloaded files."""
import json,re,urllib.request,urllib.error
VERSION='0.5.0'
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
    for asset in data.get('assets',[]):
        if asset.get('name')==name and asset.get('browser_download_url')==expected:return {'version':tag,'url':expected}
    raise RuntimeError('Release exists, but its installer is not available.')
def check_release():
    req=urllib.request.Request(f'https://api.github.com/repos/{REPO}/releases/latest',headers={'Accept':'application/vnd.github+json','User-Agent':'Bridge-Studio/'+VERSION})
    try:
        with urllib.request.urlopen(req,timeout=10) as r:return parse_release(json.load(r))
    except urllib.error.HTTPError as e:
        if e.code==404:raise RuntimeError('No public GitHub release published yet.') from e
        raise
