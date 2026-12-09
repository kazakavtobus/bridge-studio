"""Responsive, resumable preparation of pinned local model files."""
import hashlib
import json
import logging
import os
import re
import shutil
from release import VERSION
import threading
import time
import urllib.request
from pathlib import Path
from runtime import asset_path, install_root

CHUNK=1024*1024
MANIFEST=asset_path('models/qwen-manifest.json')
class Cancelled(Exception):pass

def manifest():
    items=json.loads(MANIFEST.read_text(encoding='utf-8'))
    if len(items)!=2:raise ValueError('Invalid model manifest')
    for i,item in enumerate(items,1):
        expected=f'qwen2.5-7b-instruct-q4_k_m-{i:05d}-of-00002.gguf'
        if item['name']!=expected or not re.fullmatch(r'[a-f0-9]{64}',item['sha256']) or item['size']<=0:
            raise ValueError('Invalid model entry')
        if not item['url'].startswith('https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/resolve/') or not item['url'].endswith('/'+expected):
            raise ValueError('Invalid model URL')
    return items

def directory():
    return install_root()/'models'/'qwen'

def marker_value(items):
    return hashlib.sha256(json.dumps(items,sort_keys=True).encode()).hexdigest()

def models_ready():
    try:
        items=manifest();d=directory()
        return (d/'.verified').read_text(encoding='ascii')==marker_value(items) and all((d/x['name']).stat().st_size==x['size'] for x in items)
    except (OSError,ValueError,KeyError,TypeError):
        return False

def check_cancel(stop):
    if stop.is_set():raise Cancelled()

def hash_file(path, size, report, stop):
    h=hashlib.sha256();done=0
    with path.open('rb') as r:
        while True:
            check_cancel(stop)
            data=r.read(CHUNK)
            if not data:break
            h.update(data);done+=len(data);report('verify',done,size)
    return h.hexdigest()

def fetch(item,d,report,stop,opener=None):
    opener=opener or urllib.request.build_opener()
    name=item['name'];size=item['size'];digest=item['sha256']
    dest=d/name;part=d/(name+'.part')
    if dest.is_file() and dest.stat().st_size==size:
        if hash_file(dest,size,report,stop)==digest:return
    if part.exists() and part.stat().st_size>size:part.unlink()
    if part.exists() and part.stat().st_size==size:
        if hash_file(part,size,report,stop)==digest:
            os.replace(part,dest);return
        part.unlink()
    if shutil.disk_usage(d).free < size-(part.stat().st_size if part.exists() else 0)+32*1024*1024:
        raise OSError('Not enough disk space for '+name)
    offset=part.stat().st_size if part.exists() else 0
    headers={'User-Agent':'Bridge-Studio/'+VERSION,'Accept-Encoding':'identity'}
    if offset:headers['Range']=f'bytes={offset}-'
    report('connect',offset,size)
    check_cancel(stop)
    req=urllib.request.Request(item['url'],headers=headers)
    with opener.open(req,timeout=25) as r:
        if offset and getattr(r,'status',200)==206:
            if not r.headers.get('Content-Range','').startswith(f'bytes {offset}-'):
                raise OSError('Invalid download resume response')
        elif getattr(r,'status',200)==200:
            offset=0
        else:raise OSError('Unexpected HTTP response')
        with part.open('ab' if offset else 'wb') as out:
            done=offset
            report('download',done,size)
            while True:
                check_cancel(stop)
                data=r.read(CHUNK)
                if not data:break
                done+=len(data)
                if done>size:raise OSError('Unexpected model size')
                out.write(data);report('download',done,size)
    if part.stat().st_size!=size:raise OSError('Incomplete download; retry to resume.')
    if hash_file(part,size,report,stop)!=digest:
        part.unlink()
        raise OSError('Model checksum mismatch; retry download.')
    check_cancel(stop)
    os.replace(part,dest)

def prepare(report,stop):
    check_cancel(stop)
    if models_ready():return
    items=manifest();d=directory();d.mkdir(parents=True,exist_ok=True)
    (d/'.verified').unlink(missing_ok=True)
    for index,item in enumerate(items,1):
        last=[0.0]
        def progress(stage,done,total):
            now=time.monotonic()
            if now-last[0]>.1 or done==total:
                report(stage,index,len(items),done,total);last[0]=now
        check_cancel(stop)
        fetch(item,d,progress,stop)
    check_cancel(stop)
    report('finalize',len(items),len(items),1,1)
    temp=d/'.verified.tmp'
    temp.write_text(marker_value(items),encoding='ascii')
    os.replace(temp,d/'.verified')

def prepare_silent():
    try:
        prepare(lambda *args:None,threading.Event());return 0
    except Exception:
        logging.exception('Model setup failed');return 2

def prepare_dialog():
    if models_ready():return 0
    from PySide6.QtCore import QObject, Signal, Slot, Qt, QTimer
    from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QProgressBar,QPushButton
    from language import EN
    def tr(en,ru):return en if EN else ru
    class Events(QObject):
        progress=Signal(str,int,int,object,object)
        preparation_done=Signal(int,str)
    class Dialog(QDialog):
        def __init__(self):
            super().__init__();self.stop=threading.Event();self.running=False;self.events=Events(self)
            self.setWindowTitle('Bridge Studio');self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,True)
            self.setMinimumWidth(480)
            self.setStyleSheet('QDialog{background:#151618;color:#f5f5f6;font-family:Segoe UI;font-size:14px;} QLabel{color:#f5f5f6;} QProgressBar{border:0;border-radius:5px;background:#303138;text-align:center;color:#fff;min-height:12px;} QProgressBar::chunk{border-radius:5px;background:#b9afff;} QPushButton{padding:10px 18px;border:0;border-radius:8px;background:#292a30;color:white;} QPushButton:hover{background:#383943;} QPushButton:disabled{color:#777;}')
            layout=QVBoxLayout(self);layout.setContentsMargins(26,24,26,24);layout.setSpacing(14)
            title=QLabel(tr('Preparing models','Подготовка моделей'));title.setStyleSheet('font-size:23px;font-weight:600;');layout.addWidget(title)
            self.detail=QLabel();self.detail.setWordWrap(True);layout.addWidget(self.detail)
            self.progress=QProgressBar();self.progress.setRange(0,1000);self.progress.setTextVisible(False);layout.addWidget(self.progress)
            self.amount=QLabel('');self.amount.setStyleSheet('color:#a1a2ab;');layout.addWidget(self.amount)
            row=QHBoxLayout();row.addStretch();self.retry=QPushButton(tr('Retry','Повторить'));self.retry.clicked.connect(self.start);row.addWidget(self.retry)
            self.cancel=QPushButton(tr('Cancel','Отмена'));self.cancel.clicked.connect(self.cancel_or_close);row.addWidget(self.cancel);layout.addLayout(row)
            self.events.progress.connect(self.on_progress, Qt.ConnectionType.QueuedConnection)
            self.events.preparation_done.connect(self.on_preparation_done, Qt.ConnectionType.QueuedConnection)
            QTimer.singleShot(0,self.start)
        def start(self):
            if self.running:return
            self.stop.clear();self.running=True;self.retry.hide();self.cancel.setEnabled(True);self.cancel.setText(tr('Cancel','Отмена'))
            self.detail.setText(tr('Checking local files…','Проверяем локальные файлы…'));self.amount.clear();self.progress.setRange(0,0)
            def run():
                try:prepare(self.events.progress.emit,self.stop)
                except Cancelled:self.events.preparation_done.emit(1,'')
                except Exception as e:
                    logging.exception('Model setup failed')
                    self.events.preparation_done.emit(2,str(e))
                else:self.events.preparation_done.emit(0,'')
            threading.Thread(target=run,daemon=True).start()
        @Slot(str,int,int,object,object)
        def on_progress(self,stage,index,count,done,total):
            if stage=='finalize':
                self.detail.setText(tr('Finalizing…','Завершение проверки…'));self.amount.clear();self.progress.setRange(0,0);return
            names={'verify':tr('Verifying model','Проверка модели'),'download':tr('Downloading model','Загрузка модели'),'connect':tr('Connecting…','Подключение…')}
            self.detail.setText(f'{names[stage]} · {index}/{count}')
            self.progress.setRange(0,0 if stage=='connect' else 1000)
            if stage!='connect':self.progress.setValue(int(done*1000/max(1,total)))
            self.amount.setText(f'{done/1024**3:.2f} / {total/1024**3:.2f} GB')
        @Slot(int,str)
        def on_preparation_done(self,code,error):
            self.running=False
            if code==0:
                self.detail.setText(tr('Ready','Готово'));self.progress.setRange(0,1000);self.progress.setValue(1000)
                self.accept();return
            self.progress.setRange(0,1000);self.progress.setValue(0)
            self.detail.setText(tr('Cancelled. Download can be resumed.','Отменено. Загрузку можно продолжить.') if code==1 else tr('Could not prepare models.','Не удалось подготовить модели.')+'\n'+error)
            self.amount.clear();self.retry.show();self.cancel.setEnabled(True);self.cancel.setText(tr('Close','Закрыть'))
        def cancel_or_close(self):
            if self.running:
                self.stop.set();self.cancel.setEnabled(False);self.detail.setText(tr('Cancelling…','Отмена…'))
            else:self.reject()
        def closeEvent(self,event):
            if self.running:self.cancel_or_close();event.ignore()
            else:event.accept()
        def reject(self):
            if self.running:self.cancel_or_close()
            else:super().reject()
    dialog=Dialog()
    return 0 if dialog.exec()==QDialog.DialogCode.Accepted else 2
