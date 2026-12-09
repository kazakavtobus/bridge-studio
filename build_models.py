"""Fetch pinned build assets and generate verified installer downloads."""
import hashlib, json, shutil, urllib.request, zipfile
from pathlib import Path
from huggingface_hub import hf_hub_download, HfApi

ROOT=Path(__file__).resolve().parent
QREPO='Qwen/Qwen2.5-7B-Instruct-GGUF'
QREV='bb5d59e06d9551d752d08b292a50eb208b07ab1f'
WREPO='Systran/faster-whisper-small'
WREV='536b0662742c02347bc0e980a01041f333bce120'
LLAMA='b13091'
ASSETS=ROOT/'assets'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def download(url,p):
    req=urllib.request.Request(url,headers={'User-Agent':'Bridge-Build'})
    with urllib.request.urlopen(req,timeout=180) as r, p.open('wb') as out:shutil.copyfileobj(r,out)
def main():
    w=ASSETS/'models'/'whisper-small';w.mkdir(parents=True,exist_ok=True)
    for name in ['config.json','model.bin','tokenizer.json','vocabulary.txt','README.md']:
        hf_hub_download(WREPO,name,revision=WREV,local_dir=w)
    shutil.rmtree(w/'.cache',ignore_errors=True)
    licenses=ASSETS/'licenses';licenses.mkdir(parents=True,exist_ok=True)
    p=hf_hub_download(QREPO,'LICENSE',revision=QREV,local_dir=licenses)
    Path(p).rename(licenses/'Qwen-LICENSE.txt')
    shutil.rmtree(licenses/'.cache',ignore_errors=True)
    download('https://raw.githubusercontent.com/openai/whisper/main/LICENSE',licenses/'Whisper-LICENSE.txt')
    download(f'https://raw.githubusercontent.com/ggml-org/llama.cpp/{LLAMA}/LICENSE',licenses/'llama.cpp-LICENSE.txt')
    req=urllib.request.Request(f'https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/{LLAMA}',headers={'User-Agent':'Bridge-Build'})
    with urllib.request.urlopen(req,timeout=60) as r: release=json.load(r)
    for mode in ('cpu','vulkan'):
        suffix=f'-bin-win-{mode}-x64.zip'
        item=next(a for a in release['assets'] if a['name'].endswith(suffix))
        archive=ROOT/item['name'];download(item['browser_download_url'],archive)
        if item.get('digest')!='sha256:'+sha(archive):raise RuntimeError('Engine SHA256 mismatch or missing digest')
        dest=ASSETS/'engine'/mode;dest.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                if info.is_dir():continue
                filename=Path(info.filename).name
                if filename.lower().endswith(('.exe','.dll','.txt','.md')) and (filename.lower().endswith('.dll') or filename.lower()=='llama-server.exe' or 'license' in filename.lower()):
                    with z.open(info) as inp,(dest/filename).open('wb') as out:shutil.copyfileobj(inp,out)
        archive.unlink()
        assert (dest/'llama-server.exe').is_file()
    info=HfApi().model_info(QREPO,revision=QREV,files_metadata=True)
    q=ROOT/'models'/'qwen';q.mkdir(parents=True,exist_ok=True)
    entries=[]
    for i in (1,2):
        name=f'qwen2.5-7b-instruct-q4_k_m-{i:05d}-of-00002.gguf'
        item=next(s for s in info.siblings if s.rfilename==name)
        digest=item.lfs.sha256
        size=item.size
        assert len(digest)==64 and size>0
        # Download in CI for a real local inference smoke test.
        p=Path(hf_hub_download(QREPO,name,revision=QREV,local_dir=q))
        assert p.stat().st_size==size and sha(p)==digest
        url=f'https://huggingface.co/{QREPO}/resolve/{QREV}/{name}'
        entries.append(f'Source: "{url}"; DestDir: "{{app}}\\models\\qwen"; DestName: "{name}"; Hash: "{digest}"; ExternalSize: {size}; Flags: external download ignoreversion uninsremovereadonly; Check: NeedModel(\'{name}\', \'{digest}\')')
    (ROOT/'model-files.iss').write_text('\n'.join(entries)+'\n',encoding='utf-8')
if __name__=='__main__':main()
