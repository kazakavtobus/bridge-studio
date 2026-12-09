"""Bridge Studio: native Qt 6 design system, pages, and animated audio visualizer."""
import math, html
from language import L, EN
from runtime import asset_path
import process_audio
from release import VERSION
from pathlib import Path
ASSETS=(Path(__file__).resolve().parent / "assets").as_posix()
from PySide6.QtCore import QUrl, Qt, QTimer, QSize, QByteArray, QPropertyAnimation, QEasingCurve, QVariantAnimation, QRectF
from PySide6.QtGui import QDesktopServices, QColor, QPainter, QLinearGradient, QRadialGradient, QPen, QPixmap, QIcon, QFont, QTextCursor
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QWidget,QFrame,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,QGridLayout,QStackedWidget,QComboBox,QCheckBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QTextEdit,QScrollArea,QGraphicsOpacityEffect,QSizePolicy,QButtonGroup,QApplication,QSizeGrip,QSlider,QGraphicsDropShadowEffect,QProgressBar)

PALETTES={
 'dark':dict(bg='#151020',side='#21192f',panel='#251c35',field='#302541',line='#423350',text='#f7f3ff',muted='#beb1cf',dim='#9685ac',accent='#b89aff',hover='#3b2b50',selected='#493065',primary='#e7b5ff',onprimary='#21132f',green='#91e3b6'),
 'light':dict(bg='#f7f7f9',side='#efeff2',panel='#ffffff',field='#f3f3f6',line='#e3e3e8',text='#19191e',muted='#61616c',dim='#70707a',accent='#6252b5',hover='#e8e8ed',selected='#e4e0f6',primary='#282536',onprimary='#ffffff',green='#207c50')}
ICONS={
 'voice':'<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3M8 22h8"/>',
 'text':'<path d="M4 5h16v12H9l-5 4V5ZM8 9h8M8 13h5"/>',
 'scan':'<path d="M8 3H3v5M16 3h5v5M3 16v5h5m8 0h5v-5M7 10h10M7 14h7"/>',
 'settings':'<circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2"/>',
 'sun':'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2"/>',
 'moon':'<path d="M20 15.5A9 9 0 0 1 8.5 4 9 9 0 1 0 20 15.5Z"/>',
 'copy':'<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
 'refresh':'<path d="M20 7v5h-5M4 17v-5h5M5 9a7 7 0 0 1 12-4l3 4M19 15a7 7 0 0 1-12 4l-3-4"/>',
 'play':'<path d="m9 5 11 7-11 7Z"/>',
 'shield':'<path d="M12 3 4 6v6c0 5 8 9 8 9s8-4 8-9V6l-8-3Z M9 12l2 2 4-4"/>',
 'arrow':'<path d="M5 12h14m-5-5 5 5-5 5"/>',
 'trash':'<path d="M4 7h16M9 7V4h6v3m3 0-1 14H7L6 7m4 4v6m4-6v6"/>',
 'logo':'<path d="M3 4h13v10H9l-5 5v-5H3z M19 10h2v10h-6l-4 2v-5 M7 8h5m-5 3h5"/>',
}

def icon(name,color='#a3a9ba',size=20):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'
    pix=QPixmap(size*2,size*2);pix.fill(Qt.GlobalColor.transparent);p=QPainter(pix);QSvgRenderer(QByteArray(svg.encode())).render(p);p.end();pix.setDevicePixelRatio(2);return QIcon(pix)

def label(text,role='body',wrap=False):
    w=QLabel(text);w.setObjectName(role);w.setWordWrap(wrap);w.setTextFormat(Qt.TextFormat.PlainText);return w

class AccentButton(QPushButton):
    def __init__(self,text):
        super().__init__(text)
        self.glow=QGraphicsDropShadowEffect(self)
        self.glow.setOffset(0,2);self.glow.setBlurRadius(7);self.glow.setColor(QColor(132,110,255,90));self.setGraphicsEffect(self.glow)
        self.motion=QPropertyAnimation(self.glow,b'blurRadius',self);self.motion.setDuration(190);self.motion.setEasingCurve(QEasingCurve.Type.OutCubic)
    def animate(self,end):
        self.motion.stop();self.motion.setStartValue(self.glow.blurRadius());self.motion.setEndValue(end);self.motion.start()
    def enterEvent(self,e):self.animate(24 if self.isEnabled() else 7);super().enterEvent(e)
    def leaveEvent(self,e):self.animate(7);super().leaveEvent(e)
    def mousePressEvent(self,e):self.animate(3);super().mousePressEvent(e)
    def mouseReleaseEvent(self,e):self.animate(24 if self.underMouse() else 7);super().mouseReleaseEvent(e)

class Toggle(QCheckBox):
    def __init__(self,text):
        super().__init__(text);self.setCursor(Qt.CursorShape.PointingHandCursor);self.setMinimumHeight(32)
        self.progress=float(self.isChecked())
        self.anim=QVariantAnimation(self);self.anim.setDuration(170);self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self._progress);self.toggled.connect(self._changed)
    def _progress(self,value):self.progress=float(value);self.update()
    def _changed(self,value):
        self.anim.stop();self.anim.setStartValue(self.progress);self.anim.setEndValue(float(value));self.anim.start()
    def hitButton(self,pos):return self.rect().contains(pos)
    def sizeHint(self):return QSize(self.fontMetrics().horizontalAdvance(self.text())+62,32)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);c=PALETTES[getattr(self.window(),'theme','dark')]
        y=(self.height()-22)/2;a=QColor(c['field']);b=QColor(c['accent']);t=self.progress
        fill=QColor.fromRgbF(a.redF()*(1-t)+b.redF()*t,a.greenF()*(1-t)+b.greenF()*t,a.blueF()*(1-t)+b.blueF()*t)
        p.setOpacity(1 if self.isEnabled() else .45);p.setPen(QPen(QColor(c['dim']),1));p.setBrush(fill);p.drawRoundedRect(QRectF(1,y,40,22),11,11)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#ffffff'));p.drawEllipse(QRectF(4+18*t,y+3,16,16))
        p.setPen(QColor(c['text']));p.drawText(QRectF(51,0,self.width()-51,self.height()),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,self.text())
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor(c['accent']),1,Qt.PenStyle.DotLine));p.drawRoundedRect(QRectF(0,y-3,42,28),12,12)
        p.end()

class ValueSlider(QWidget):
    def __init__(self,minimum,maximum,value,suffix='',scale=1):
        super().__init__();self.scale=scale;self.suffix=suffix
        row=QHBoxLayout(self);row.setContentsMargins(0,0,0,0);row.setSpacing(12)
        self.slider=QSlider(Qt.Orientation.Horizontal);self.slider.setRange(round(minimum*scale),round(maximum*scale));self.slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.readout=QLabel();self.readout.setObjectName('valueReadout');self.readout.setAlignment(Qt.AlignmentFlag.AlignCenter);self.readout.setMinimumWidth(60)
        row.addWidget(self.slider,1);row.addWidget(self.readout);self.slider.valueChanged.connect(self._sync);self.setValue(value);self._sync(self.slider.value());self.valueChanged=self.slider.valueChanged
    def _sync(self,v):self.readout.setText((f'{v/self.scale:.3f}' if self.scale!=1 else str(v))+self.suffix)
    def value(self):return self.slider.value()/self.scale if self.scale!=1 else self.slider.value()
    def setValue(self,value):self.slider.setValue(round(value*self.scale))

def button(text,role='secondary',fn=None):
    b=AccentButton(text) if role=='primary' else QPushButton(text);b.setObjectName(role);b.setCursor(Qt.CursorShape.PointingHandCursor);b.setMinimumHeight(40)
    if fn:b.clicked.connect(fn)
    return b

def panel():
    w=QFrame();w.setObjectName('panel');l=QVBoxLayout(w);l.setContentsMargins(24,22,24,22);l.setSpacing(16);return w,l

def page():
    w=QWidget();l=QVBoxLayout(w);l.setContentsMargins(0,0,0,0);l.setSpacing(20);return w,l

def header(l,kicker,title,desc):
    l.addWidget(label(title,'pageTitle'))
    if desc:l.addWidget(label(desc,'muted',True))

def stylesheet(p):
    return f'''
    QWidget {{background:transparent;color:{p['text']};font-family:"Segoe UI Variable","Segoe UI";font-size:15px;}}
    QWidget#window {{background:{'qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #302044,stop:.43 #171323,stop:.78 #20152c,stop:1 #331b3a)' if p is PALETTES['dark'] else 'qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #eae2fb,stop:.55 #f8f6fc,stop:1 #f5e6f4)'};border:1px solid {p['line']};border-radius:20px;}}
    QFrame#titlebar {{background:{p['side']};border-bottom:1px solid {p['line']};border-top-left-radius:16px;border-top-right-radius:16px;}} QPushButton#windowButton,QPushButton#windowClose {{background:transparent;border:0;padding:0;font-size:19px;}} QPushButton#windowButton:hover {{background:{p['hover']};}} QPushButton#windowClose:hover {{background:#c42b3d;color:white;}}
    QFrame#sidebar {{background:{'rgba(36,25,52,170)' if p is PALETTES['dark'] else 'rgba(255,255,255,150)'};border:1px solid {p['line']};border-radius:16px;}}
    QFrame#panel {{background:{'qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba(85,59,115,135),stop:.6 rgba(42,29,61,170),stop:1 rgba(52,30,67,180))' if p is PALETTES['dark'] else 'rgba(255,255,255,190)'};border:1px solid {p['line']};border-radius:20px;}}
    QFrame#footer {{background:{p['side']};border:1px solid {p['line']};border-radius:12px;}}
    QLabel#brand {{font-size:24px;font-weight:700;}}
    QLabel#eyebrow {{font-size:11px;font-weight:700;color:{p['accent']};}}
    QLabel#pageTitle {{font-size:34px;font-weight:650;}}
    QLabel#sectionTitle {{font-size:16px;font-weight:600;}}
    QLabel#muted {{color:{p['muted']};font-size:13px;}}
    QLabel#tiny {{color:{p['dim']};font-size:11px;}}
    QLabel#good {{color:{p['green']};font-size:12px;font-weight:600;}}
    QLabel#status {{color:{p['muted']};font-size:12px;}}
    QPushButton {{background:{p['field']};border:1px solid {p['line']};border-radius:9px;padding:8px 14px;font-weight:500;}}
    QPushButton:hover {{background:{p['hover']};border-color:{p['dim']};}}
    QPushButton:pressed {{background:{p['selected']};}}
    QPushButton:disabled {{color:{p['dim']};border-color:{p['line']};background:{p['field']};}}
    QPushButton#primary {{background:{p['primary']};color:{p['onprimary']};border:1px solid {p['primary']};font-weight:700;border-radius:13px;background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {p['primary']},stop:1 {p['accent']});}}
    QPushButton#primary:hover {{border-color:{p['text']};background:{p['primary']};}}
    QPushButton#primary:disabled {{background:{p['hover']};color:{p['dim']};border-color:{p['line']};}}
    QPushButton#nav {{text-align:left;background:transparent;border:1px solid transparent;color:{p['muted']};padding:11px 14px;font-weight:600;}}
    QPushButton#nav:hover {{background:{p['hover']};color:{p['text']};}}
    QPushButton#nav:checked {{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {p['selected']},stop:1 {p['panel']});border-color:{p['line']};color:{p['accent']};}}
    QTextEdit#transcript {{background:transparent;border:0;padding:0;}}
    QFrame#footer {{background:transparent;border:0;}}
    QPushButton#quiet {{background:transparent;border:1px solid transparent;color:{p['muted']};}}
    QPushButton#quiet:hover {{background:{p['hover']};color:{p['text']};}}
    QComboBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QTextEdit {{background:{p['field']};border:1px solid {p['line']};border-radius:11px;padding:10px;selection-background-color:{p['accent']};selection-color:{p['onprimary']};}}
    QPlainTextEdit:focus,QTextEdit:focus,QComboBox:focus {{border:1px solid {p['accent']};}}
    QComboBox::drop-down {{border:0;width:30px;}} QComboBox::down-arrow {{image:url("{ASSETS}/chevron.svg");width:16px;height:16px;}} QComboBox QAbstractItemView {{background:{p['panel']};color:{p['text']};selection-background-color:{p['selected']};border:1px solid {p['line']};}}
    QCheckBox {{spacing:9px;color:{p['text']};}} QCheckBox::indicator {{width:17px;height:17px;border-radius:5px;border:1px solid {p['dim']};background:{p['field']};}} QCheckBox::indicator:checked {{background:{p['primary']};border-color:{p['primary']};image:url("{ASSETS}/check.svg");}}
    QSlider::groove:horizontal {{height:5px;border-radius:2px;background:{p['line']};}}
    QSlider::sub-page:horizontal {{background:{p['accent']};border-radius:2px;}}
    QSlider::handle:horizontal {{background:{p['text']};border:2px solid {p['accent']};width:15px;height:15px;margin:-6px 0;border-radius:8px;}}
    QSlider::handle:horizontal:hover {{background:{p['accent']};}}
    QLabel#valueReadout {{background:{p['field']};border-radius:8px;padding:7px;color:{p['text']};font-size:13px;}}
    QScrollArea {{border:0;}} QScrollBar:vertical {{background:transparent;width:5px;margin:2px 0;}} QScrollBar::handle:vertical {{background:{p['line']};min-height:40px;border-radius:2px;}} QScrollBar::handle:vertical:hover {{background:{p['dim']};}} QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}} QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {{background:transparent;}}
    QToolTip {{background:{p['panel']};color:{p['text']};border:1px solid {p['line']};padding:6px;}}
    '''

class Wave(QWidget):
    def __init__(self):
        super().__init__();self.setFixedHeight(62);self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);self.level=0.;self.smooth=0.;self.phase=0.;self.active=False;self.palette_data=PALETTES['dark'];self.setAccessibleName(L('Уровень звука'));self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(25)
    def tick(self):
        if not self.isVisible() or (not self.active and self.smooth<.0001):return
        self.phase+=.16;self.smooth=self.smooth*.78+(self.level if self.active else 0)*.22;self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);w=self.width();h=self.height();n=max(18,min(76,int(w/8)));spacing=w/n
        for i in range(n):
            x=(i+.5)*spacing;env=.2+.8*math.sin(math.pi*i/max(1,n-1));shape=.25+.75*abs(math.sin(i*.65+self.phase)*math.cos(i*.17-self.phase*.5));a=3+min(43,self.smooth*550)*shape*env
            c=QColor(self.palette_data['accent'] if self.active else self.palette_data['dim']);c.setAlpha(220 if self.active else 80);p.setPen(QPen(c,2.4,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawLine(int(x),int(h*.5-a/2),int(x),int(h*.5+a/2))
        p.end()

class Transcript(QTextEdit):
    def __init__(self,placeholder):
        super().__init__();self.setObjectName("transcript");self.setReadOnly(True);self.setPlaceholderText(placeholder);self.entries=[];self.palette_data=PALETTES['dark']
    def add_entry(self,stamp,src,dst):
        self.entries.append((stamp,src,dst));self.entries=self.entries[-150:];self.render_entries()
    def render_entries(self):
        p=self.palette_data;items=[]
        for stamp,src,dst in self.entries:
            esc=lambda s:html.escape(s).replace('\n','<br>')
            items.append(f'<p style="margin-top:22px;margin-bottom:5px;color:{p["dim"]};font-size:9pt;font-weight:400">{esc(stamp)}</p><p style="font-size:15pt;font-weight:500;color:{p["text"]};margin:0 0 5px 0">{esc(dst)}</p><p style="font-size:11pt;color:{p["muted"]};margin:0 0 12px 0">{esc(src)}</p>')
        self.setHtml(''.join(items));self.moveCursor(QTextCursor.MoveOperation.End)
    def clear(self):
        self.entries=[];super().clear()

class TitleBar(QFrame):
    def __init__(self,window):
        super().__init__();self.window=window;self.setObjectName('titlebar');self.setFixedHeight(45)
        l=QHBoxLayout(self);l.setContentsMargins(15,0,6,0);l.setSpacing(3)
        logo=QLabel();logo.setPixmap(QIcon(str(asset_path('bridge.ico'))).pixmap(20,20));l.addWidget(logo);l.addWidget(label('Bridge','muted'));l.addStretch()
        for text,tip,fn in [('−',L('Minimize'),window.showMinimized),('□',L('Maximize / restore'),self.maximize),('×',L('Close'),window.close)]:
            b=QPushButton(text);b.setObjectName('windowClose' if text=='×' else 'windowButton');b.setFixedSize(44,34);b.setToolTip(tip);b.setAccessibleName(tip);b.clicked.connect(fn);l.addWidget(b)
    def maximize(self):
        if self.window.isMaximized():self.window.showNormal()
        else:self.window.showMaximized()
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton and self.window.windowHandle():self.window.windowHandle().startSystemMove()
    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:self.maximize()

def language_combo(value,auto=False):
    c=QComboBox()
    if auto:c.addItem(L('Auto / Авто'),None)
    c.addItem('English','en');c.addItem('Русский','ru');c.setCurrentIndex(max(0,c.findData(value)));return c

def swap_languages(a,b):
    x,y=a.currentData(),b.currentData()
    if x is None:x='en' if y=='ru' else 'ru'
    a.setCurrentIndex(a.findData(y));b.setCurrentIndex(b.findData(x))

class StudioUI:
    def ui(self):
        self.setObjectName('window');self.resize(1160,760);self.setMinimumSize(900,620);self.theme=self.settings.get('theme','dark');self.theme=self.theme if self.theme in PALETTES else 'dark';self.icon_widgets=[];self.nav=[]
        shell=QVBoxLayout(self);shell.setContentsMargins(0,0,0,0);shell.setSpacing(0);shell.addWidget(TitleBar(self));body=QWidget();shell.addWidget(body,1);outer=QHBoxLayout(body);outer.setContentsMargins(10,8,10,10);outer.setSpacing(6)
        sidebar=QFrame();sidebar.setObjectName('sidebar');sidebar.setFixedWidth(192);side=QVBoxLayout(sidebar);side.setContentsMargins(14,24,14,18);side.setSpacing(5);outer.addWidget(sidebar)
        brandrow=QHBoxLayout();self.brand_icon=QLabel();self.brand_icon.setFixedSize(38,38);brandrow.addWidget(self.brand_icon);brandrow.addWidget(label('bridge.','brand'));brandrow.addStretch();side.addLayout(brandrow);side.addSpacing(30)
        self.tabs=QStackedWidget();self.nav_group=QButtonGroup(self);self.nav_group.setExclusive(True)
        for i,(name,ico) in enumerate([(L('Голос'),'voice'),(L('Переписка'),'text'),(L('Настройки'),'settings'),(L('Субтитры'),'scan')]):
            b=button(name,'nav',lambda checked=False,n=i:self.navigate(n));b.setCheckable(True);b.setIconSize(QSize(19,19));self.nav_group.addButton(b,i);self.nav.append((b,ico));side.addWidget(b)
        self.nav[0][0].setChecked(True);side.addStretch();side.addWidget(label('●  '+L('Local · private'),'good'));side.addWidget(label('Bridge '+VERSION,'tiny'));self.theme_btn=button(L('Светлая тема'),'quiet',self.toggle_theme);side.addWidget(self.theme_btn)
        content=QWidget();root=QVBoxLayout(content);root.setContentsMargins(24,16,20,8);root.setSpacing(10);outer.addWidget(content,1);root.addWidget(self.tabs,1)
        self.build_voice();self.build_text();self.build_settings();self.build_subtitles();self.tabs.currentChanged.connect(self.sync_nav)
        footer=QFrame();footer.setObjectName('footer');fl=QHBoxLayout(footer);fl.setContentsMargins(13,9,13,9);self.status=label(L('Готов к запуску'),'status',True);self.status.setMinimumHeight(26);fl.addWidget(self.status,1);fl.addWidget(QSizeGrip(self));root.addWidget(footer)
        self.apply_theme();self.update_voice_ui()
    def decorated(self,b,ico):
        self.icon_widgets.append((b,ico));b.setIconSize(QSize(17,17));return b
    def navigate(self,i):
        if i!=self.tabs.currentIndex():self.tabs.setCurrentIndex(i)
    def sync_nav(self,i):
        for j,(b,ico) in enumerate(self.nav):b.setChecked(i==j);b.setIcon(icon(ico,PALETTES[self.theme]['accent' if i==j else 'muted']))
        # Animate a single transition at a time; remove effect when it finishes.
        if getattr(self,'_transition',None) is not None:
            self._transition.stop();self._transition.deleteLater();self._transition=None
            self._transition_page.setGraphicsEffect(None)
        w=self.tabs.currentWidget();eff=QGraphicsOpacityEffect(w);w.setGraphicsEffect(eff);eff.setOpacity(.65);anim=QPropertyAnimation(eff,b'opacity',w);anim.setDuration(240);anim.setStartValue(.65);anim.setEndValue(1.0);anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._transition=anim;self._transition_page=w
        def finish():
            if self._transition is anim:
                self._transition=None;anim.deleteLater();w.setGraphicsEffect(None)
        anim.finished.connect(finish);anim.start()
    def apply_theme(self):
        p=PALETTES[self.theme];self.wave.palette_data=p;self.wave.update();self.setStyleSheet(stylesheet(p));self.brand_icon.setPixmap(icon('logo',p['accent'],32).pixmap(32,32));self.theme_btn.setText(L('Светлая тема') if self.theme=='dark' else L('Тёмная тема'));self.theme_btn.setIcon(icon('sun' if self.theme=='dark' else 'moon',p['muted']));
        for i,(b,ico) in enumerate(self.nav):b.setIcon(icon(ico,p['accent' if i==self.tabs.currentIndex() else 'muted']))
        for b,ico in self.icon_widgets:b.setIcon(icon(ico,p['muted']))
        for t in (self.history,):t.palette_data=p;t.render_entries()
    def toggle_theme(self):
        self.theme='light' if self.theme=='dark' else 'dark';self.apply_theme()
    def build_voice(self):
        w,l=page();header(l,'',L('Голос'),'');hero,hl=panel();r=QHBoxLayout();self.source=language_combo(self.settings.get('source','ru' if EN else 'en'),True);self.target=language_combo(self.settings.get('target','en' if EN else 'ru'));r.addWidget(self.source,1);self.swap_voice=button('⇄','quiet',lambda:swap_languages(self.source,self.target));self.swap_voice.setFixedWidth(44);r.addWidget(self.swap_voice);r.addWidget(self.target,1);r.addStretch();self.voice_state=label(L('Выключен'),'muted');r.addWidget(self.voice_state);hl.addLayout(r)
        self.wave=Wave();hl.addWidget(self.wave)
        ar=QHBoxLayout();ar.addWidget(label(L('Audio source'),'sectionTitle'));self.application=QComboBox();self.application.addItem(L('All system audio'),None);self.application.setEnabled(process_audio.supported());self.application.currentIndexChanged.connect(lambda _:self.device.setEnabled(not self.application.currentData() and self.voice_stop is None) if hasattr(self,'device') else None);ar.addWidget(self.application,1);hl.addLayout(ar)
        r=QHBoxLayout();r.setSpacing(10);self.device=QComboBox();self.device.addItem(L('Default output'),None);self.device.setMinimumHeight(44);self.device.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);r.addWidget(self.device,1);self.refresh=self.decorated(button('','quiet',self.load_devices),'refresh');self.refresh.setFixedWidth(44);self.refresh.setToolTip(L('Обновить устройства'));self.refresh.setAccessibleName(L('Обновить устройства'));r.addWidget(self.refresh);self.voice_btn=button(L('Начать'),'primary',self.toggle_voice);self.voice_btn.setMinimumWidth(126);self.voice_btn.setMinimumHeight(44);r.addWidget(self.voice_btn);hl.addLayout(r);self.meter=label('');self.meter.hide();l.addWidget(hero)
        hist,hh=panel();r=QHBoxLayout();r.addWidget(label(L('Диалог'),'sectionTitle'));r.addStretch();self.show_overlay=Toggle(L('Субтитры'));self.show_overlay.setToolTip(L('Показывать перевод поверх окон'));self.show_overlay.setChecked(self.settings.get('show_overlay',True));r.addWidget(self.show_overlay);self.history=Transcript(L('Перевод появится здесь'));clear=self.decorated(button('','quiet',self.history.clear),'trash');clear.setFixedWidth(40);clear.setToolTip(L('Очистить диалог'));clear.setAccessibleName(L('Очистить диалог'));r.addWidget(clear);hh.addLayout(r);hh.addWidget(self.history,1);l.addWidget(hist,1);self.tabs.addWidget(w)
    def build_text(self):
        w,l=page();header(l,'',L('Переписка'),'');p,pl=panel();r=QHBoxLayout();r.setSpacing(22);left=QVBoxLayout();left.setSpacing(12);left.addWidget(label(L('Исходный текст'),'sectionTitle'));self.input=QPlainTextEdit();self.input.setPlaceholderText(L('Введи сообщение…'));left.addWidget(self.input,1);r.addLayout(left,1);right=QVBoxLayout();right.setSpacing(12);right.addWidget(label(L('Перевод'),'sectionTitle'));self.result=QPlainTextEdit();self.result.setReadOnly(True);self.result.setPlaceholderText('');right.addWidget(self.result,1);r.addLayout(right,1);pl.addLayout(r,1)
        r=QHBoxLayout();r.setSpacing(10);self.text_source=language_combo(self.settings.get('text_source','en' if EN else 'ru'),True);self.text_target=language_combo(self.settings.get('text_target','ru' if EN else 'en'));r.addWidget(self.text_source);r.addWidget(button('⇄','quiet',lambda:swap_languages(self.text_source,self.text_target)));r.addWidget(self.text_target);r.addWidget(button(L('Перевести'),'primary',self.translate_box));r.addStretch();self.copy_btn=self.decorated(button(L('Копировать'),fn=self.copy_translation),'copy');r.addWidget(self.copy_btn);pl.addLayout(r);l.addWidget(p,1);self.tabs.addWidget(w)
    def copy_translation(self):
        if self.result.toPlainText():QApplication.clipboard().setText(self.result.toPlainText());self.status.setText(L('Перевод скопирован.'))
    def build_settings(self):
        w,l=page();header(l,'',L('Настройки'),L('Personalize your Bridge experience.'));sc=QScrollArea();sc.setWidgetResizable(True);inner,il=page();sc.setWidget(inner);l.addWidget(sc,1)
        p,pl=panel();pl.addWidget(label(L('Локальные модели'),'sectionTitle'));self.speed=QComboBox();self.speed.addItem(L('Instant'),'fast');self.speed.addItem(L('Balanced'),'balanced');self.speed.addItem(L('Quality'),'quality');self.speed.setCurrentIndex(max(0,self.speed.findData(self.settings.get('speed','balanced'))));self.setting_rows(pl,[(L('Performance'),L('Fast and Balanced: OPUS-MT; Quality: Qwen 7B'),self.speed)]);self.gpu=Toggle(L('Ускорение Whisper через NVIDIA CUDA'));self.gpu.setChecked(self.settings.get('gpu_v6',True));self.threshold=ValueSlider(.001,.08,self.settings.get('threshold',.007),scale=1000);self.setting_rows(pl,[(L('Чувствительность'),L('Меньше = выше чувствительность'),self.threshold)]);pl.addWidget(self.gpu);self.gpu.setToolTip(L('NVIDIA runtime included; compatible driver required. CPU fallback is automatic.'));self.model_btn=button(L('Check local engine'),fn=self.prepare_model);pl.addWidget(self.model_btn);il.addWidget(p)
        p,pl=panel();pl.addWidget(label(L('Диагностика'),'sectionTitle'));self.performance_label=label(L('Start voice translation to measure latency'),'muted',True);pl.addWidget(self.performance_label);pl.addWidget(button(L('Проверить локальный перевод'),fn=lambda:self.manual('Бро, ты сегодня вечером зайдёшь в игру?' if self.target.currentData()=='en' else 'Hey bro, are you hopping on tonight?',self.target.currentData(),False)));pl.addWidget(label(L('Горячие клавиши'),'sectionTitle'));pl.addWidget(label(L('Ctrl+Alt+F7 — английский   ·   F8 — русский   ·   F11 — голос'),'muted',True));il.addWidget(p);p,pl=panel();pl.addWidget(label('Bridge '+VERSION,'sectionTitle'));self.update_btn=button(L('Check for updates'),fn=self.check_updates);pl.addWidget(self.update_btn);self.update_progress=QProgressBar();self.update_progress.setRange(0,100);self.update_progress.hide();pl.addWidget(self.update_progress);il.addWidget(p);il.addWidget(label(L('Local engines: Whisper Small · OPUS-MT INT8 · Qwen 7B')+'\n'+L('Models included. Translation runs offline.'),'tiny',True));il.addStretch();self.tabs.addWidget(w)
    def build_subtitles(self):
        w,l=page();header(l,'',L('Субтитры'),L('Customize the overlay without leaving your game.'))
        sc=QScrollArea();sc.setWidgetResizable(True);inner,il=page();sc.setWidget(inner);l.addWidget(sc,1)
        p,pl=panel();pl.addWidget(label(L('Live preview'),'sectionTitle'))
        self.preview=QLabel();self.preview.setMinimumHeight(116);self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter);self.preview.setWordWrap(True);pl.addWidget(self.preview);il.addWidget(p)
        p,pl=panel();pl.addWidget(label(L('Оверлей субтитров'),'sectionTitle'))
        def combo(items,setting,default):
            c=QComboBox()
            for title,val in items:c.addItem(L(title),val)
            c.setCurrentIndex(max(0,c.findData(self.settings.get(setting,default))));return c
        self.screen=QComboBox();self.screen.addItems([f'{i+1}: {s.name()}' for i,s in enumerate(QApplication.screens())]);self.screen.setCurrentIndex(max(0,min(self.settings.get('screen',0),self.screen.count()-1)))
        self.position=combo([('Bottom','bottom'),('Center','center'),('Top','top'),('Custom','custom')],'position','top' if self.settings.get('top') else 'bottom')
        self.subtitle_style=combo([('Glass','glass'),('Shadow','shadow'),('Cinema outline','outline'),('Text only','plain')],'subtitle_style','glass')
        self.original=Toggle(L('Показывать оригинал'));self.original.setChecked(self.settings.get('original',False))
        self.duration=ValueSlider(2,30,self.settings.get('duration',9),' s' if EN else ' сек.')
        self.subtitle_size=ValueSlider(16,56,self.settings.get('subtitle_size',24),' px')
        self.subtitle_opacity=ValueSlider(0,100,self.settings.get('subtitle_opacity',82),' %')
        self.text_opacity=ValueSlider(40,100,self.settings.get('text_opacity',100),' %')
        self.subtitle_width=ValueSlider(30,95,self.settings.get('subtitle_width',85),' %')
        self.subtitle_x=ValueSlider(0,100,self.settings.get('subtitle_x',50),' %')
        self.subtitle_y=ValueSlider(0,100,self.settings.get('subtitle_y',85),' %')
        self.subtitle_color=combo([('White','#ffffff'),('Warm','#fff3d4'),('Lavender','#e3d4ff'),('Mint','#b9ffe1')],'subtitle_color','#ffffff')
        self.subtitle_weight=combo([('Regular',400),('Medium',500),('Bold',700)],'subtitle_weight',700)
        self.subtitle_effect=ValueSlider(1,6,self.settings.get('subtitle_effect',3),' px')
        self.subtitle_fade=Toggle(L('Smooth animation'));self.subtitle_fade.setChecked(self.settings.get('subtitle_fade',True))
        self.setting_rows(pl,[(L('Style'),'',self.subtitle_style),(L('Монитор'),'',self.screen),(L('Position'),'',self.position),(L('Horizontal position'),'',self.subtitle_x),(L('Vertical position'),'',self.subtitle_y),(L('Размер текста'),'',self.subtitle_size),(L('Text color'),'',self.subtitle_color),(L('Text weight'),'',self.subtitle_weight),(L('Text opacity'),'',self.text_opacity),(L('Плотность фона'),'',self.subtitle_opacity),(L('Shadow / outline strength'),'',self.subtitle_effect),(L('Maximum width'),'',self.subtitle_width),(L('Время показа'),'',self.duration)])
        pl.addWidget(self.original);pl.addWidget(self.subtitle_fade)
        pl.addWidget(button(L('Предпросмотр субтитров'),'primary',lambda:self.display('Hey bro, are you hopping on tonight?',L('Sample translation'),'TEST')))
        il.addWidget(p);il.addStretch();self.tabs.addWidget(w)
        for ctrl in (self.subtitle_style,self.position,self.subtitle_color,self.subtitle_weight):ctrl.currentIndexChanged.connect(self.refresh_subtitle_preview)
        for ctrl in (self.subtitle_size,self.subtitle_opacity,self.text_opacity,self.subtitle_effect):ctrl.valueChanged.connect(self.refresh_subtitle_preview)
        self.original.toggled.connect(self.refresh_subtitle_preview);self.refresh_subtitle_preview()
    def refresh_subtitle_preview(self,*_):
        custom=self.position.currentData()=='custom';self.subtitle_x.setEnabled(custom);self.subtitle_y.setEnabled(custom)
        style=self.subtitle_style.currentData();self.subtitle_opacity.setEnabled(style=='glass');self.subtitle_effect.setEnabled(style in ('shadow','outline'))
        a=round(self.text_opacity.value()*255/100);color=QColor(self.subtitle_color.currentData());bg=round(self.subtitle_opacity.value()*255/100) if style=='glass' else 0
        self.preview.setStyleSheet(f'background:rgba(15,9,24,{bg});border-radius:16px;color:rgba({color.red()},{color.green()},{color.blue()},{a});font-size:{min(32,self.subtitle_size.value())}px;font-weight:{self.subtitle_weight.currentData()};padding:12px;')
        self.preview.setText(L('Sample translation')+('\nHey bro, are you hopping on tonight?' if self.original.isChecked() else ''))
        self.preview.setGraphicsEffect(None)
        if style in ('shadow','outline'):
            effect=QGraphicsDropShadowEffect(self.preview);effect.setColor(QColor('#000000'));effect.setOffset(0,2 if style=='shadow' else 0);effect.setBlurRadius(self.subtitle_effect.value()*2);self.preview.setGraphicsEffect(effect)

    def setting_rows(self,layout,rows):
        for name,desc,control in rows:
            r=QHBoxLayout();c=QVBoxLayout();c.setSpacing(3);c.addWidget(label(name));control.setToolTip(desc);r.addLayout(c,1);control.setMinimumHeight(38);control.setMinimumWidth(240 if isinstance(control,ValueSlider) else 190);r.addWidget(control);layout.addLayout(r)
    def update_voice_ui(self):
        active=self.voice_stop is not None and not self.voice_stop.is_set();self.wave.active=False;self.wave.level=0
        self.voice_state.setText(L('Подключение…') if active else L('Выключен'))
