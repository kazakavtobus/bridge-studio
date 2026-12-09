"""Bundle only official Windows NVIDIA redistributable runtime DLLs and terms."""
import hashlib,shutil,tempfile,urllib.request,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CUDA='https://developer.download.nvidia.com/compute/cuda/redist/'
CUDNN='https://developer.download.nvidia.com/compute/cudnn/redist/'
ARCHIVES=[
 ('cudart',CUDA+'cuda_cudart/windows-x86_64/cuda_cudart-windows-x86_64-12.6.77-archive.zip','7a313bc0c93b1a50bb03aa9783a199ae70c3b66e2d8084da65e8254a8577b925'),
 ('cublas',CUDA+'libcublas/windows-x86_64/libcublas-windows-x86_64-12.6.4.1-archive.zip','1a87ec80f8c0e5a39badc87010d479930c5b63abd788b3a05bd688a5980a3d07'),
 ('nvrtc',CUDA+'cuda_nvrtc/windows-x86_64/cuda_nvrtc-windows-x86_64-12.6.85-archive.zip','b1221a95a3758561bc73c56905743730f7459cbaff54a4870aa899fa3489219e'),
 ('cudnn',CUDNN+'cudnn/windows-x86_64/cudnn-windows-x86_64-9.5.1.17_cuda12-archive.zip','3a4cecc8b6d6aa7f6777620e6f2c129b76be635357c4506f2c4ccdbe0e2a1641'),
]
def main():
    dest=ROOT/'assets'/'cuda';dest.mkdir(parents=True,exist_ok=True)
    lic=ROOT/'assets'/'licenses';lic.mkdir(parents=True,exist_ok=True)
    terms=[]
    with tempfile.TemporaryDirectory() as td:
        archive=Path(td)/'runtime.zip'
        for name,url,expected in ARCHIVES:
            print('Fetching official NVIDIA '+name,flush=True)
            req=urllib.request.Request(url,headers={'User-Agent':'Bridge-Build'})
            with urllib.request.urlopen(req,timeout=180) as r,archive.open('wb') as out:shutil.copyfileobj(r,out)
            with archive.open('rb') as r:assert hashlib.file_digest(r,'sha256').hexdigest()==expected,'NVIDIA archive checksum mismatch'
            found=[];license_text=None
            with zipfile.ZipFile(archive) as z:
                for info in z.infolist():
                    filename=Path(info.filename).name
                    if info.is_dir():continue
                    if filename.lower() in ('license','license.txt','eula.txt') and license_text is None:
                        license_text=z.read(info)
                    if filename.lower().endswith('.dll') and '/bin/' in info.filename.replace('\\','/').lower():
                        with z.open(info) as inp,(dest/filename).open('wb') as out:shutil.copyfileobj(inp,out)
                        found.append(filename)
            assert found,'No NVIDIA runtime DLLs in '+name
            assert license_text,'Missing NVIDIA runtime license '+name
            (lic/('NVIDIA-'+name+'.txt')).write_bytes(license_text)
            terms.append(license_text.decode('utf-8-sig',errors='replace'))
            archive.unlink()
    assert all((dest/n).is_file() for n in ('cublas64_12.dll','cublasLt64_12.dll','cudnn64_9.dll'))
    header='Bridge Studio includes NVIDIA CUDA/cuBLAS/cuDNN runtime DLLs solely for local inference on compatible NVIDIA GPUs. By installing, you agree to the following applicable NVIDIA terms. Do not separately redistribute these runtime components. NVIDIA is not affiliated with or endorsing Bridge Studio.\n\n'
    (lic/'NVIDIA-terms.txt').write_text(header+'\n\n'.join(dict.fromkeys(terms)),encoding='utf-8-sig')
if __name__=='__main__':main()
