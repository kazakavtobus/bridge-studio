from language import L, EN
import sys, os, time, threading, queue, ctypes, traceback, json
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import Qt, QObject, Signal, QTimer, QSize, QPropertyAnimation, QEasingCurve, QUrl, QRectF, QPointF
from PySide6.QtGui import QFont, QTextCursor, QCursor, QFontMetrics, QIcon, QDesktopServices, QColor, QPainter, QPen, QTextLayout, QTextOption, QTextCharFormat
from PySide6.QtWidgets import (QApplication,QWidget,QLabel,QPushButton,QComboBox,QVBoxLayout,QHBoxLayout,QGridLayout,QTextEdit,QPlainTextEdit,QTabWidget,QFrame,QCheckBox,QSpinBox,QDoubleSpinBox,QMessageBox,QGraphicsDropShadowEffect)
from core import Translator, Segmenter, profile, put_latest, segment_expired
from fast_mt import FastTranslator
import logging
import process_audio
from release import VERSION, check_release, download_update, launch_update, update_result
from runtime import ensure_engine, require_model, pull_model, asset_path, configure_logging, whisper_path, engine_backend, configure_cuda, stop_engine
from design import StudioUI, icon, paint_shell

TITLE='Bridge • Discord Translator'
HOME=Path(os.environ.get('LOCALAPPDATA',str(Path.home()))) / 'DiscordBridge'
HOME.mkdir(parents=True,exist_ok=True)
SETTINGS=HOME/'settings.json'
STYLE='''QWidget {background:#12141a;color:#eef0f5;font-family:"Segoe UI";font-size:14px;} QLabel {background:transparent;} QFrame#panel {background:#1b1e27;border:1px solid #2c303c;border-radius:12px;} QPushButton {background:#303647;border:1px solid #41495d;border-radius:8px;padding:10px 14px;font-weight:600;} QPushButton:hover {background:#3a4358;} QPushButton:disabled {color:#687080;background:#20232b;} QPushButton#primary {background:#6869e8;border:1px solid #7778f5;color:white;} QPushButton#primary:hover {background:#797bf5;} QComboBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QTextEdit {background:#191c24;border:1px solid #353b49;border-radius:8px;padding:7px;selection-background-color:#6869e8;} QComboBox::drop-down {border:0;width:25px;} QTabWidget::pane {border:0;} QTabBar::tab {padding:10px 16px;color:#a6aebf;background:#191c24;border-radius:7px;margin-right:4px;} QTabBar::tab:selected {background:#303647;color:#fff;} QCheckBox {spacing:8px;} QCheckBox::indicator {width:17px;height:17px;}'''

class Bus(QObject):
    status=Signal(str); voice=Signal(int,str,str); partial=Signal(int,str,str); performance=Signal(int,object); text=Signal(str,str,str); release=Signal(object); devices=Signal(object); update_progress=Signal(int); update_ready=Signal(object)
    action=Signal(str); error=Signal(str); audio=Signal(float); voice_done=Signal(int)

class CaptionLabel(QLabel):
    def __init__(self):
        super().__init__();self.outline=0;self.caption_color=QColor('white')
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r=self.contentsRect();layout=QTextLayout(self.text(),self.font());opt=QTextOption();opt.setAlignment(Qt.AlignmentFlag.AlignHCenter);opt.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere);layout.setTextOption(opt)
        fmt=QTextCharFormat();fmt.setForeground(self.caption_color)
        if self.outline:fmt.setTextOutline(QPen(QColor(0,0,0,240),self.outline,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
        fr=QTextLayout.FormatRange();fr.start=0;fr.length=len(self.text().encode('utf-16-le'))//2;fr.format=fmt;layout.setFormats([fr])
        from PySide6.QtCore import QPointF
        layout.beginLayout();y=0
        while True:
            line=layout.createLine()
            if not line.isValid():break
            line.setLineWidth(r.width());line.setPosition(QPointF(0,y));y+=line.height()
        layout.endLayout();layout.draw(p,QPointF(r.x(),r.y()+max(0,(r.height()-y)/2)));p.end()

class Overlay(QWidget):
    """Independent, non-activating, mouse-transparent subtitle window."""
    def __init__(self):
        super().__init__(None,Qt.WindowType.FramelessWindowHint|Qt.WindowType.Tool|Qt.WindowType.WindowStaysOnTopHint|Qt.WindowType.WindowTransparentForInput|Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0)
        self.frame=QFrame();self.frame.setObjectName('captionFrame');self.layout_=QVBoxLayout(self.frame);self.layout_.setContentsMargins(24,12,24,12);self.layout_.setSpacing(5)
        self.ru=CaptionLabel();self.en=CaptionLabel()
        for w in (self.ru,self.en):
            w.setTextFormat(Qt.TextFormat.PlainText);w.setWordWrap(True);w.setAlignment(Qt.AlignmentFlag.AlignCenter);self.layout_.addWidget(w)
        outer.addWidget(self.frame)
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.fade_out)
        self.animation=QPropertyAnimation(self,b'windowOpacity',self);self.animation.setEasingCurve(QEasingCurve.Type.OutCubic);self.animation.finished.connect(self.animation_done)
        self._dismissing=False
    def animation_done(self):
        if self._dismissing:self.hide()
    def fade_out(self):
        if not self.isVisible():return
        if not getattr(self,'fade',True):self.hide();return
        self.animation.stop();self._dismissing=True;self.animation.setDuration(240);self.animation.setStartValue(self.windowOpacity());self.animation.setEndValue(0.0);self.animation.start()
    def hideEvent(self,event):
        self.timer.stop();self.animation.stop();self._dismissing=False;super().hideEvent(event)
    def display(self,source,translation,kind='LIVE',seconds=9,screen_index=0,top=False,original=False,font_size=24,background=82,position=None,style='glass',text_opacity=100,color='#ffffff',weight=700,max_width=85,x=50,y=85,strength=3,fade=True):
        screens=QApplication.screens()
        if not screens or not translation.strip():return
        g=screens[min(max(screen_index,0),len(screens)-1)].availableGeometry()
        self.timer.stop();self.animation.stop();self._dismissing=False
        visible=self.isVisible();start=self.windowOpacity() if visible else 0.0
        self.fade=fade
        bg=round(background*255/100) if style=='glass' else 0
        self.setStyleSheet(f'QWidget{{background:transparent;}} QFrame#captionFrame{{background:rgba(23,16,35,{bg});border:1px solid rgba(255,255,255,{24 if bg else 0});border-radius:18px;}} QLabel{{border:0;background:transparent;}}')
        for w,size in ((self.ru,font_size),(self.en,max(12,round(font_size*.65)))):
            w.setStyleSheet(f'font-family:"Segoe UI Variable","Segoe UI";font-size:{size}px;font-weight:{weight};')
            c=QColor(color);c.setAlpha(round(255*text_opacity/100));w.caption_color=c;w.outline=strength if style=='outline' else 0;w.setGraphicsEffect(None)
            if style=='shadow':
                e=QGraphicsDropShadowEffect(w);e.setColor(QColor(0,0,0,240));e.setBlurRadius(strength*3+2);e.setOffset(0,2);w.setGraphicsEffect(e)
        self.ru.setText(translation);self.en.setText(source);self.en.setVisible(original and bool(source))
        maximum=max(200,int(g.width()*max_width/100));natural=max(QFontMetrics(self.ru.font()).horizontalAdvance(line) for line in translation.splitlines() or [''])
        if original and source:natural=max(natural,max(QFontMetrics(self.en.font()).horizontalAdvance(line) for line in source.splitlines()))
        width=min(maximum,max(min(200,maximum),natural+52));self.setFixedWidth(width)
        self.layout_.activate();self.adjustSize();self.resize(width,self.sizeHint().height());position=position or ('top' if top else 'bottom');left=g.x()+(g.width()-width)//2;yy=g.y()+34 if position=='top' else g.y()+(g.height()-self.height())//2 if position=='center' else g.bottom()-self.height()-42
        if position=='custom':left=g.x()+round((g.width()-width)*x/100);yy=g.y()+round(max(0,g.height()-self.height())*y/100)
        self.move(left,max(g.y(),yy))
        self.setWindowOpacity(start);self.show();self.raise_()
        if sys.platform=='win32':
            # Keep the independent tool window above ordinary windows, without stealing focus.
            from ctypes import wintypes
            setpos=ctypes.windll.user32.SetWindowPos
            setpos.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_uint]
            setpos.restype=wintypes.BOOL
            setpos(wintypes.HWND(int(self.winId())),wintypes.HWND(-1),0,0,0,0,0x0001|0x0002|0x0010)
        if fade and start<.99:
            self.animation.setDuration(190);self.animation.setStartValue(start);self.animation.setEndValue(1.0);self.animation.start()
        else:self.setWindowOpacity(1.0)
        self.timer.start(seconds*1000)

class AudioEngine:
    def __init__(self,bus,translator):self.bus=bus;self.translator=translator;self.model=None;self.model_key=None;self.model_lock=threading.Lock();self.asr_device='CPU';self.fast_translator=FastTranslator()
    def devices(self):
        import pyaudiowpatch as p
        with p.PyAudio() as pa:
            default=pa.get_default_wasapi_loopback()['index']
            return [(int(d['index']),d['name'],int(d['index'])==default) for d in pa.get_loopback_device_info_generator()]
    def run(self,stop,generation,device,modelname,gpu,threshold,source,target,mode,application=None):
        cfg=profile(mode);q=queue.Queue(maxsize=2);phrases=queue.Queue(maxsize=2);dropped=[0,0]
        def capture():
            try:
                import numpy as np
                import pyaudiowpatch as p
                from scipy.signal import resample_poly
                from math import gcd
                if application:
                    seg=Segmenter(process_audio.RATE,threshold=threshold,min_sec=cfg['min_sec'],max_sec=cfg['max_sec'],silence=cfg['silence'])
                    def receive(data):
                        a=np.frombuffer(data,dtype=np.int16).astype(np.float32).reshape(-1,2).mean(axis=1)/32768
                        self.bus.audio.emit(float(np.sqrt(np.mean(a*a))))
                        out=seg.push(a)
                        if out is not None and put_latest(q,(out,time.monotonic())):dropped[0]+=1
                    process_audio.capture(application,stop,receive,lambda active:self.bus.status.emit((L('Слушаю: ') if active else L('Waiting for application: '))+application))
                    return
                with p.PyAudio() as pa:
                    d=pa.get_default_wasapi_loopback() if device is None else pa.get_device_info_by_index(device)
                    rate=int(d['defaultSampleRate']);ch=int(d['maxInputChannels']);n=max(256,int(rate*.05));seg=Segmenter(rate,threshold=threshold,min_sec=cfg['min_sec'],max_sec=cfg['max_sec'],silence=cfg['silence'])
                    def callback(data,frames,ti,flags):
                        if stop.is_set():return (None,p.paComplete)
                        a=np.frombuffer(data,dtype=np.int16).astype(np.float32).reshape(-1,ch).mean(axis=1)/32768
                        self.bus.audio.emit(float(np.sqrt(np.mean(a*a))))
                        out=seg.push(a)
                        if out is not None:
                            if put_latest(q,(out,time.monotonic())):dropped[0]+=1
                        return (None,p.paContinue)
                    with pa.open(format=p.paInt16,channels=ch,rate=rate,input=True,input_device_index=int(d['index']),frames_per_buffer=n,stream_callback=callback) as stream:
                        self.bus.status.emit(L('Слушаю: ')+d['name'])
                        while not stop.is_set() and stream.is_active():time.sleep(.12)
                        if not stop.is_set():raise RuntimeError(L('Аудиопоток остановился.'))
            except Exception as e:
                if not stop.is_set():self.bus.error.emit(L('Захват аудио: ')+str(e))
                stop.set()
        def translate_worker():
            while not stop.is_set():
                try:text,lang,ended,asr_ms,asr_device=phrases.get(timeout=.15)
                except queue.Empty:continue
                if stop.is_set():break
                if segment_expired(ended,mode):dropped[1]+=1;continue
                started=time.monotonic()
                def partial(value):
                    if not stop.is_set():self.bus.partial.emit(generation,text,value)
                try:
                    if mode=='quality':
                        translated=self.translator.translate(text,target,'voice',lang,mode=mode,on_partial=partial,stop=stop)
                        backend='Qwen '+(engine_backend() or '—').upper()
                    else:
                        translated=self.fast_translator.translate(text,target,lang,beam=cfg['mt_beam'])
                        backend='OPUS-MT CPU'
                except Exception as e:
                    if not stop.is_set():self.bus.error.emit(L('Перевод голоса: ')+str(e))
                    continue
                if translated and not stop.is_set():
                    now=time.monotonic()
                    self.bus.voice.emit(generation,text,translated)
                    self.bus.performance.emit(generation,{'asr':asr_device,'engine':backend,'asr_ms':asr_ms,'translation_ms':round((now-started)*1000),'total_ms':round((now-ended)*1000),'dropped':sum(dropped)})
        try:
            import numpy as np
            from scipy.signal import resample_poly
            from math import gcd
            import pyaudiowpatch as p
            self.bus.status.emit(L('Warming up models…'))
            if mode=='quality':require_model(self.translator.model)
            else:self.fast_translator.warmup(source,target,cfg['mt_beam'])
            if stop.is_set():return
            from faster_whisper import WhisperModel
            def load_asr(use_gpu):
                if use_gpu:configure_cuda()
                m=WhisperModel(whisper_path(),local_files_only=True,device='cuda' if use_gpu else 'cpu',compute_type='int8_float16' if use_gpu else 'int8',cpu_threads=max(2,min(5,(os.cpu_count() or 4)//2)))
                # Force lazy CUDA initialization before opening audio capture.
                parts,_=m.transcribe(np.zeros(16000,dtype=np.float32),language=source or 'en',beam_size=1,vad_filter=False,max_new_tokens=1,condition_on_previous_text=False)
                list(parts)
                return m
            with self.model_lock:
                key=(modelname,gpu)
                if key!=self.model_key:
                    self.bus.status.emit(L('Загружаю Whisper…'))
                    self.model=None;self.model_key=None
                    try:
                        self.model=load_asr(gpu)
                        self.asr_device='CUDA' if gpu else 'CPU'
                    except Exception:
                        if not gpu:raise
                        logging.exception('CUDA initialization failed; using CPU')
                        self.bus.status.emit(L('CUDA недоступна; перехожу на CPU.'))
                        self.model=load_asr(False)
                        self.asr_device='CPU'
                    self.model_key=key
                model=self.model
            if stop.is_set():return
            if application:rate=process_audio.RATE
            else:
                with p.PyAudio() as pa:
                    d=pa.get_default_wasapi_loopback() if device is None else pa.get_device_info_by_index(device);rate=int(d['defaultSampleRate']);device=int(d['index'])
            worker=threading.Thread(target=capture,daemon=True);worker.start()
            threading.Thread(target=translate_worker,daemon=True).start()
            while not stop.is_set():
                try:a,ended=q.get(timeout=.15)
                except queue.Empty:continue
                if segment_expired(ended,mode):dropped[0]+=1;continue
                started=time.monotonic()
                divisor=gcd(rate,16000);a=resample_poly(a,16000//divisor,rate//divisor).astype(np.float32)
                try:
                    parts,info=model.transcribe(a,language=source,beam_size=cfg['beam'],condition_on_previous_text=False,vad_filter=True,vad_parameters={'min_silence_duration_ms':250},no_speech_threshold=.6)
                    text=' '.join(s.text.strip() for s in parts).strip()
                except Exception as e:
                    if self.asr_device!='CUDA':raise
                    logging.exception('CUDA inference failed; using CPU')
                    self.bus.status.emit(L('Ошибка GPU; переключаю Whisper на CPU.'))
                    with self.model_lock:
                        self.model=load_asr(False);model=self.model;self.asr_device='CPU'
                    parts,info=model.transcribe(a,language=source,beam_size=cfg['beam'],condition_on_previous_text=False,vad_filter=True,vad_parameters={'min_silence_duration_ms':250},no_speech_threshold=.6)
                    text=' '.join(s.text.strip() for s in parts).strip()
                if not text or stop.is_set():continue
                if put_latest(phrases,(text,source or (info.language if info.language in ('ru','en') else None),ended,round((time.monotonic()-started)*1000),self.asr_device)):dropped[1]+=1
        except Exception as e:
            if not stop.is_set():self.bus.error.emit('Whisper: '+str(e))
        finally:stop.set();self.bus.voice_done.emit(generation)

class App(StudioUI, QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle('Bridge Studio');self.setWindowIcon(QIcon(str(asset_path('bridge.ico'))));self.setWindowFlag(Qt.WindowType.FramelessWindowHint,True);self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground,True)
        self.bus=Bus();self.translator=Translator();self.engine=AudioEngine(self.bus,self.translator);self.overlay=Overlay();self.voice_stop=None;self.voice_gen=0;self.manual_busy=False;self.hotkeys=[];self.last_audio=0;self.update_url=None;self.update_info=None;self.updating=False;self.loading_devices=False
        try:self.settings=json.loads(SETTINGS.read_text(encoding='utf-8'))
        except Exception:self.settings={}
        self.ui();self.bind();QTimer.singleShot(100,self.load_devices);QTimer.singleShot(150,self.register_hotkeys);QTimer.singleShot(350,self.show_update_result)
    def paintEvent(self,event):
        p=QPainter(self)
        paint_shell(p,QRectF(self.rect()),getattr(self,'theme','dark'),self.isMaximized())
        p.end()
    def bind(self):
        b=self.bus;b.status.connect(self.status.setText);b.error.connect(lambda x:self.status.setText('⚠ '+x));b.voice.connect(self.on_voice);b.partial.connect(self.on_partial);b.performance.connect(self.on_performance);b.text.connect(self.on_text);b.action.connect(self.on_action);b.voice_done.connect(self.on_voice_done);b.audio.connect(self.on_audio);b.release.connect(self.on_release);b.devices.connect(self.on_devices);b.update_progress.connect(self.on_update_progress);b.update_ready.connect(self.on_update_ready)
    def change_model(self,x):self.translator.model=x
    def load_devices(self):
        if self.loading_devices:return
        self.loading_devices=True;self.refresh.setEnabled(False)
        def run():
            try:self.bus.devices.emit((self.engine.devices(),process_audio.applications()))
            except Exception as e:self.bus.devices.emit(str(e))
        threading.Thread(target=run,daemon=True).start()
    def on_devices(self,items):
        self.loading_devices=False;self.refresh.setEnabled(self.voice_stop is None)
        if isinstance(items,str):self.status.setText('Audio: '+items);return
        items,apps=items
        old_app=self.application.currentData() if getattr(self,'_sources_loaded',False) else self.settings.get('application');self._sources_loaded=True;self.application.clear();self.application.addItem(icon('audio','#d3b1ff',16),L('All system audio'),None)
        for name,title in apps:self.application.addItem(icon('audio','#c5a5ff',16),title,name)
        if old_app and self.application.findData(old_app)<0 and process_audio.supported():self.application.addItem(old_app+' · '+L('Not running'),old_app)
        self.application.setCurrentIndex(max(0,self.application.findData(old_app)))
        self.application.setEnabled(self.voice_stop is None and process_audio.supported());self.device.setEnabled(self.voice_stop is None and not self.application.currentData());self.device.setting_row.setVisible(not self.application.currentData())
        old=self.device.currentText() if getattr(self,'_device_loaded',False) and self.device.currentData() is not None else self.settings.get('capture_device_name') if not getattr(self,'_device_loaded',False) else None;self._device_loaded=True;self.device.clear();self.device.addItem(L('Default output'),None)
        for i,name,default in items:self.device.addItem(name,i)
        self.device.setCurrentIndex(max(0,self.device.findText(old))) if old else self.device.setCurrentIndex(0)
    def show_update_result(self):
        value=update_result()
        if value=='ok':self.status.setText(L('Update installed successfully')+' · '+VERSION)
        elif value:self.status.setText(L('Update failed: ')+value);self.update_btn.setToolTip(str(HOME/'update-install.log'))
    def check_updates(self):
        if self.updating:return
        if self.update_info:
            self.updating=True;self.update_btn.setEnabled(False);self.update_progress.setVisible(True);self.update_progress.setValue(0)
            def fetch():
                try:self.bus.update_ready.emit(download_update(self.update_info,self.bus.update_progress.emit))
                except Exception as e:self.bus.update_ready.emit({'error':str(e)})
            threading.Thread(target=fetch,daemon=True).start();return
        self.update_btn.setEnabled(False);self.update_btn.setText(L('Checking…'))
        def run():
            try:self.bus.release.emit(check_release())
            except Exception as e:self.bus.release.emit({'error':str(e)})
        threading.Thread(target=run,daemon=True).start()
    def on_release(self,result):
        self.update_btn.setEnabled(True);self.update_btn.setText(L('Check for updates'))
        if 'error' in result:self.status.setText(result['error']);return
        if result.get('url'):
            self.update_info=result;self.update_btn.setText(L('Install update')+' '+result['version']);self.status.setText(L('Update available: ')+result['version'])
        else:self.status.setText(L('Bridge is up to date.'))
    def on_update_progress(self,percent):
        self.update_progress.setValue(percent);self.update_btn.setText(L('Downloading update')+f' {percent}%')
    def on_update_ready(self,result):
        self.updating=False;self.update_btn.setEnabled(True);self.update_btn.setText(L('Install update'))
        if isinstance(result,dict):self.status.setText(result['error']);self.update_btn.setText(L('Retry update'));return
        try:
            self.update_btn.setText(L('Installing update…'));self.update_btn.setEnabled(False);self.status.setText(L('Installing update…'))
            if self.voice_stop:self.voice_stop.set()
            stop_engine();launch_update(result);self.close();QApplication.quit()
        except Exception as e:
            logging.exception('Update launch failed');self.status.setText(L('Update failed: ')+str(e));self.update_btn.setEnabled(True);self.update_btn.setText(L('Retry update'))
    def prepare_model(self):
        if not self.model_btn.isEnabled():return
        model=self.translator.model;self.model_btn.setEnabled(False)
        def run():
            try:ensure_engine();pull_model(model,self.bus.status.emit);self.bus.status.emit(L('Model ready'))
            except Exception as e:self.bus.error.emit(str(e))
            finally:self.bus.action.emit('model_ready')
        threading.Thread(target=run,daemon=True).start()
    def on_audio(self,level):
        now=time.monotonic()
        if now-self.last_audio>.2:
            self.last_audio=now
            if self.voice_stop is None or self.voice_stop.is_set():return
            self.wave.active=True;self.voice_state.setText(L('●  Слушаю'));self.wave.level=level;self.meter.setText(f'Уровень звука: {min(100,round(level*650))}%')
    def toggle_voice(self):
        if self.voice_stop is not None:
            self.voice_stop.set();self.voice_btn.setEnabled(False);self.status.setText(L('Останавливаю голосовой перевод…'));self.overlay.hide();self.update_voice_ui();return
        if self.source.currentData()==self.target.currentData():self.status.setText(L('Choose different languages'));return
        self.source.setEnabled(False);self.target.setEnabled(False);self.swap_voice.setEnabled(False);self.voice_gen+=1;self.voice_stop=threading.Event();self.voice_btn.setText(L('Стоп'));self.refresh.setEnabled(False);self.application.setEnabled(False);self.device.setEnabled(False);self.gpu.setEnabled(False);self.speed.setEnabled(False);self.performance_label.setText(L('Measuring…'));self.update_voice_ui()
        args=(self.voice_stop,self.voice_gen,self.device.currentData(),'small',self.gpu.isChecked(),self.threshold.value(),self.source.currentData(),self.target.currentData(),self.speed.currentData(),self.application.currentData());threading.Thread(target=self.engine.run,args=args,daemon=True).start()
    def on_voice_done(self,gen):
        if gen!=self.voice_gen:return
        self.voice_stop=None;self.source.setEnabled(True);self.target.setEnabled(True);self.swap_voice.setEnabled(True);self.voice_btn.setText(L('Начать'));self.voice_btn.setEnabled(True);self.refresh.setEnabled(not self.loading_devices);self.application.setEnabled(process_audio.supported());self.device.setEnabled(not self.application.currentData());self.gpu.setEnabled(True);self.speed.setEnabled(True);self.meter.setText('Уровень звука: —');self.update_voice_ui()
        if self.status.text().startswith(L('Останавливаю')):self.status.setText(L('Голосовой перевод остановлен.'))
    def display(self,src,dst,kind):self.overlay.display(src,dst,kind,self.duration.value(),self.screen.currentIndex(),False,self.original.isChecked(),self.subtitle_size.value(),self.subtitle_opacity.value(),position=self.position.currentData(),style=self.subtitle_style.currentData(),text_opacity=self.text_opacity.value(),color=self.subtitle_color.currentData(),weight=self.subtitle_weight.currentData(),max_width=self.subtitle_width.value(),x=self.subtitle_x.value(),y=self.subtitle_y.value(),strength=self.subtitle_effect.value(),fade=self.subtitle_fade.isChecked())
    def current_voice(self,gen):
        return gen==self.voice_gen and self.voice_stop is not None and not self.voice_stop.is_set()
    def on_partial(self,gen,src,dst):
        if self.current_voice(gen) and self.show_overlay.isChecked():self.display(src,dst,'LIVE')
    def on_performance(self,gen,data):
        if not self.current_voice(gen):return
        backend=data.get('engine') or '—'
        self.latency_value.setText(f"{data['total_ms']} ms");self.backend_value.setText(data['asr']+' · '+backend);self.drop_value.setText(str(data['dropped']));self.latency_chart.append(data['total_ms']);self.drop_chart.append(data['dropped'])
        self.performance_label.setText(
            f"Whisper {data['asr']} · {backend}\n"
            f"{L('Recognition')}: {data['asr_ms']} ms · {L('Translation')}: {data['translation_ms']} ms\n"
            f"{L('After speech')}: {data['total_ms']} ms · {L('Dropped segments')}: {data['dropped']}")
    def on_voice(self,gen,src,dst):
        if not self.current_voice(gen):return
        self.history.add_entry(f'{datetime.now():%H:%M:%S}',src,dst,self.source.currentData(),self.target.currentData())
        if self.show_overlay.isChecked():self.display(src,dst,'LIVE')
    def translate_box(self):self.manual(self.input.toPlainText(),self.text_target.currentData(),False,self.text_source.currentData())
    def manual(self,src,target,copy,source=None):
        if self.manual_busy:self.status.setText(L('Уже перевожу сообщение…'));return
        if not src.strip():self.status.setText(L('Сначала выдели или введи текст.'));return
        if len(src)>3500:self.status.setText(L('Выдели не более 3500 символов.'));return
        self.manual_busy=True;self.status.setText(L('Перевожу локально…'))
        def run():
            try:require_model(self.translator.model);dst=self.translator.translate(src,target,'manual',source);self.bus.text.emit(src,dst,'copy' if copy else 'show')
            except Exception as e:self.bus.text.emit('',str(e),'error')
        threading.Thread(target=run,daemon=True).start()
    def on_text(self,src,dst,mode):
        self.manual_busy=False
        if mode=='error':self.status.setText('⚠ '+dst);return
        self.result.setPlainText(dst)
        if mode=='copy':QApplication.clipboard().setText(dst);self.status.setText(L('Перевод скопирован. Вставь Ctrl+V.'));self.display(src,dst,'TEXT')
        else:self.status.setText(L('Перевод готов.'));self.tabs.setCurrentIndex(1)
    def register_hotkeys(self):
        try:
            import keyboard
            for key,act in [('f7','en'),('f8','ru'),('f11','voice')]:self.hotkeys.append(keyboard.add_hotkey('ctrl+alt+'+key,lambda a=act:self.bus.action.emit(a),suppress=False,trigger_on_release=True))
        except Exception as e:self.status.setText(L('Горячие клавиши: ')+str(e))
    def on_action(self,action):
        if action=='model_ready':self.model_btn.setEnabled(True);return
        if action.startswith('clipboard_'):
            self.manual_busy=False;self.manual(QApplication.clipboard().text(),action.removeprefix('clipboard_'),True);return
        if action=='voice':self.toggle_voice();return
        if self.manual_busy:return
        # Clipboard capture is asynchronous; leave the foreground app focused.
        try:
            import keyboard
            seq=ctypes.windll.user32.GetClipboardSequenceNumber();self.manual_busy=True
            def capture():
                try:
                    for _ in range(25):
                        if not any(keyboard.is_pressed(k) for k in ('ctrl','alt','f7','f8')):break
                        time.sleep(.025)
                    else:raise RuntimeError(L('Отпусти клавиши и повтори.'))
                    keyboard.send('ctrl+c')
                    for _ in range(30):
                        time.sleep(.035)
                        if ctypes.windll.user32.GetClipboardSequenceNumber()!=seq:
                            self.bus.action.emit('clipboard_'+action);return
                    raise RuntimeError(L('Не удалось скопировать выделение. Выдели текст и повтори.'))
                except Exception as e:self.bus.text.emit('',str(e),'error')
            threading.Thread(target=capture,daemon=True).start()
        except Exception as e:self.manual_busy=False;self.status.setText(str(e))
    def closeEvent(self,event):
        if self.voice_stop:self.voice_stop.set()
        try:
            import keyboard
            for h in self.hotkeys:keyboard.remove_hotkey(h)
        except Exception:pass
        self.overlay.close()
        try:SETTINGS.write_text(json.dumps({'model':self.translator.model,'whisper':'small','application':self.application.currentData(),'capture_device_name':self.device.currentText() if self.device.currentData() is not None else None,'gpu':self.gpu.isChecked(),'gpu_v6':self.gpu.isChecked(),'threshold':self.threshold.value(),'screen':self.screen.currentIndex(),'position':self.position.currentData(),'subtitle_style':self.subtitle_style.currentData(),'text_opacity':self.text_opacity.value(),'subtitle_color':self.subtitle_color.currentData(),'subtitle_weight':self.subtitle_weight.currentData(),'subtitle_width':self.subtitle_width.value(),'subtitle_x':self.subtitle_x.value(),'subtitle_y':self.subtitle_y.value(),'subtitle_effect':self.subtitle_effect.value(),'subtitle_fade':self.subtitle_fade.isChecked(),'original':self.original.isChecked(),'duration':self.duration.value(),'subtitle_size':self.subtitle_size.value(),'subtitle_opacity':self.subtitle_opacity.value(),'source':self.source.currentData(),'target':self.target.currentData(),'text_source':self.text_source.currentData(),'text_target':self.text_target.currentData(),'speed':self.speed.currentData(),'theme':self.theme,'show_overlay':self.show_overlay.isChecked()},ensure_ascii=False),encoding='utf-8')
        except Exception:pass
        event.accept()

if __name__=='__main__':
    if sys.platform!='win32':sys.exit('Bridge requires Windows 10/11.')
    try:ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:pass
    configure_logging()
    try:ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Bridge.Studio.Desktop')
    except Exception:pass
    if '--update-probe' in sys.argv:
        Path(sys.argv[sys.argv.index('--update-probe')+1]).write_text(VERSION,encoding='utf-8');sys.exit(0)
    if '--test-native-update' in sys.argv:
        i=sys.argv.index('--test-native-update');launch_update(sys.argv[i+1],probe=sys.argv[i+2]);sys.exit(0)
    configure_cuda()
    if '--test-fast-translation' in sys.argv:
        from fast_mt import self_test
        try:sys.exit(self_test())
        except Exception:
            logging.exception('Packaged OPUS smoke test failed');sys.exit(2)
    from model_setup import models_ready, prepare_dialog, prepare_silent
    if '--prepare-models-silent' in sys.argv:sys.exit(prepare_silent())
    app=QApplication([sys.argv[0]]);app.setApplicationName(TITLE);app.setWindowIcon(QIcon(str(asset_path('bridge.ico'))))
    if '--prepare-models' in sys.argv:sys.exit(prepare_dialog())
    if not models_ready() and prepare_dialog()!=0:sys.exit(2)
    window=App();window.show();sys.exit(app.exec())
