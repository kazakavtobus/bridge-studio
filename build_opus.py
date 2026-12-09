"""Convert official pinned Marian models to CTranslate2 INT8 in a build-only environment."""
import subprocess,sys,shutil
from pathlib import Path
from huggingface_hub import snapshot_download
from ctranslate2.converters import TransformersConverter

ROOT=Path(__file__).resolve().parent
MODELS={
'en-ru':('bb09c99d180016eac6819df3dae68edb1690fdee','Apache-2.0'),
'ru-en':('fbd6dc73284f95536648512cc21d57f19191961a','CC-BY-4.0'),
}
def main():
    for pair,(rev,license_name) in MODELS.items():
        name='Helsinki-NLP/opus-mt-'+pair
        src=Path(snapshot_download(name,revision=rev,allow_patterns=['config.json','generation_config.json','pytorch_model.bin','source.spm','target.spm','vocab.json','tokenizer_config.json','README.md']))
        dest=ROOT/'assets'/'models'/('opus-'+pair)
        dest.parent.mkdir(parents=True,exist_ok=True)
        TransformersConverter(str(src),copy_files=['source.spm','target.spm','vocab.json','README.md']).convert(str(dest),quantization='int8',force=True)
        assert all((dest/n).is_file() for n in ('model.bin','source.spm','target.spm'))
        (dest/'ATTRIBUTION.txt').write_text(f'Helsinki-NLP / University of Helsinki Language Technology Research Group\nOriginal: https://huggingface.co/{name}/tree/{rev}\nLicense: {license_name}\nhttps://www.apache.org/licenses/LICENSE-2.0 or https://creativecommons.org/licenses/by/4.0/ as indicated above.\nModified: converted to CTranslate2 INT8 by Bridge Studio.\nOPUS-MT: J. Tiedemann and S. Thottingal, EAMT 2020.\n',encoding='utf-8')
    from urllib.request import urlopen
    licenses=ROOT/'assets'/'licenses';licenses.mkdir(parents=True,exist_ok=True)
    for name,url in [('OPUS-Apache-2.0.txt','https://www.apache.org/licenses/LICENSE-2.0.txt'),('OPUS-CC-BY-4.0.txt','https://creativecommons.org/licenses/by/4.0/legalcode.txt')]:
        with urlopen(url,timeout=45) as r:(licenses/name).write_bytes(r.read())
if __name__=='__main__':main()
