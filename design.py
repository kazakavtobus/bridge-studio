"""Bridge Studio: native Qt 6 design system, pages, and animated audio visualizer."""
import math, html
from language import L, EN
from runtime import asset_path
import process_audio
from release import VERSION
from pathlib import Path
ASSETS=(Path(__file__).resolve().parent / "assets").as_posix()
from PySide6.QtCore import QUrl, Qt, QTimer, QSize, QByteArray, QPropertyAnimation, QEasingCurve, QVariantAnimation, QRectF, QPointF
from PySide6.QtGui import QDesktopServices, QColor, QPainter, QLinearGradient, QRadialGradient, QPen, QPixmap, QIcon, QFont, QTextCursor, QPainterPath, QConicalGradient
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QWidget,QFrame,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,QGridLayout,QStackedWidget,QComboBox,QCheckBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QTextEdit,QScrollArea,QGraphicsOpacityEffect,QSizePolicy,QButtonGroup,QApplication,QSizeGrip,QSlider,QGraphicsDropShadowEffect,QProgressBar)

PALETTES={
 'dark':dict(bg='#100f1c',side='#1c192b',panel='#211e32',field='#27243c',line='#433b58',text='#faf7ff',muted='#c0b9d1',dim='#9990ad',accent='#c2aaff',hover='#3a3150',selected='#483468',primary='#d4b8ff',onprimary='#241135',green='#9ae8c1'),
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
 'stop':'<rect x="6" y="6" width="12" height="12" rx="2"/>',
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
    QWidget#window {{background:transparent;}}
    QFrame#titlebar {{background:transparent;border-bottom:1px solid {p['line']};border-top-left-radius:20px;border-top-right-radius:20px;}} QPushButton#windowButton,QPushButton#windowClose {{background:transparent;border:0;padding:0;font-size:19px;}} QPushButton#windowButton:hover {{background:{p['hover']};}} QPushButton#windowClose:hover {{background:#c42b3d;color:white;}}
    QFrame#sidebar {{background:{'rgba(25,22,42,224)' if p is PALETTES['dark'] else 'rgba(255,255,255,150)'};border:1px solid {p['line']};border-radius:16px;}}
    QFrame#panel {{background:{'qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba(63,49,89,220),stop:0.6 rgba(33,28,51,238),stop:1 rgba(40,28,55,230))' if p is PALETTES['dark'] else 'rgba(255,255,255,190)'};border:1px solid {p['line']};border-radius:20px;}}
    QFrame#footer {{background:{p['side']};border:1px solid {p['line']};border-radius:12px;}}
    QLabel#brand {{font-size:29px;font-weight:750;}}
    QLabel#heroTitle {{font-size:30px;font-weight:750;}}
    QLabel#metric {{font-size:23px;font-weight:700;}}
    QLabel#metricSmall {{font-size:15px;font-weight:650;}}
    QFrame#hero {{background:{'qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #34234f,stop:0.55 #211c3b,stop:1 #402044)' if p is PALETTES['dark'] else 'qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #e9d9ff,stop:0.55 #f9f5ff,stop:1 #f4dff2)'};border:1px solid {p['line']};border-radius:24px;}}
    QFrame#metricCard {{background:{p['panel']};border:1px solid {p['line']};border-radius:15px;}}
    QFrame#sideInfo {{background:{p['field']};border:1px solid {p['line']};border-radius:14px;}}
    QLabel#navCaption {{font-size:10px;font-weight:700;color:{p['dim']};}}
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
    QPushButton#primary[active="true"] {{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #ffc1df,stop:1 #f294b4);color:#441831;border-color:#ffc1df;}}
    QProgressBar {{background:{p['field']};border:1px solid {p['line']};border-radius:7px;min-height:12px;text-align:center;}} QProgressBar::chunk {{border-radius:6px;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #9c7dff,stop:1 #e7a5e8);}}
    QPushButton#primary:disabled {{background:{p['hover']};color:{p['dim']};border-color:{p['line']};}}
    QPushButton#nav {{text-align:left;background:transparent;border:1px solid transparent;color:{p['muted']};padding:13px 15px;font-weight:600;border-radius:12px;}}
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

def paint_shell(p,r,theme='dark',maximized=False):
    """Opaque scene even on WA_TranslucentBackground; clear corners only."""
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    rect=QRectF(r).adjusted(.5,.5,-.5,-.5);radius=0 if maximized else 22
    path=QPainterPath();path.addRoundedRect(rect,radius,radius)
    dark=theme=='dark'
    grad=QLinearGradient(rect.topLeft(),rect.bottomRight())
    stops=((0,'#1c142e'),(.48,'#100e1a'),(1,'#27172e')) if dark else ((0,'#eae2f8'),(.52,'#f9f7fe'),(1,'#f2e3f4'))
    for at,c in stops:grad.setColorAt(at,QColor(c))
    p.setPen(Qt.PenStyle.NoPen);p.fillPath(path,grad)
    p.save();p.setClipPath(path)
    for cx,cy,extent,color,alpha in ((.05,.05,.58,'#8051d0',55),(.92,.10,.53,'#7543bc',45),(.85,.96,.58,'#b84b91',45)):
        glow=QRadialGradient(QPointF(rect.width()*cx,rect.height()*cy),max(1,rect.width()*extent))
        c=QColor(color);c.setAlpha(alpha if dark else alpha//2);glow.setColorAt(0,c);c.setAlpha(0);glow.setColorAt(1,c);p.fillPath(path,glow)
    p.restore();p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor('#514063' if dark else '#cfc2e0'),1));p.drawPath(path)

class Wave(QWidget):
    """Hand-painted spectral orb, reactive to incoming signal."""
    def __init__(self):
        super().__init__();self.setMinimumSize(200,148);self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding);self.level=0.;self.smooth=0.;self.phase=0.;self.active=False;self.palette_data=PALETTES['dark'];self.setAccessibleName(L('Уровень звука'));self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(33)
    def tick(self):
        if not self.isVisible() or (not self.active and self.smooth<.0001):return
        self.phase+=.085;self.smooth=self.smooth*.75+(self.level if self.active else 0)*.25;self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w,h=self.width(),self.height();cx,cy=w*.5,h*.5;r=min(w,h)*.35;center=QPointF(cx,cy);dark=self.palette_data is PALETTES['dark']
        glow=QRadialGradient(center,r*1.65);glow.setColorAt(0,QColor(153,101,255,90 if dark else 45));glow.setColorAt(.55,QColor(160,84,229,65 if dark else 30));glow.setColorAt(1,QColor(130,87,255,0));p.setPen(Qt.PenStyle.NoPen);p.setBrush(glow);p.drawEllipse(center,r*1.65,r*1.65)
        for k in range(3):
            c=QColor('#d2b7ff');c.setAlpha(24+k*13);p.setPen(QPen(c,1));p.setBrush(Qt.BrushStyle.NoBrush);rr=r*(1.15+k*.14);p.drawEllipse(center,rr,rr)
        face=QRadialGradient(QPointF(cx-r*.34,cy-r*.38),r*1.75);face.setColorAt(0,QColor('#b99bf4'));face.setColorAt(.33,QColor('#7253bd'));face.setColorAt(.74,QColor('#35234f'));face.setColorAt(1,QColor('#171127'))
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(face);p.drawEllipse(center,r,r)
        rim=QConicalGradient(center,35+self.phase*12)
        for at,c in [(0,'#b7a0ff'),(.28,'#6f65df'),(.5,'#ffb2dc'),(.75,'#80c9f1'),(1,'#b7a0ff')]:rim.setColorAt(at,QColor(c))
        from PySide6.QtGui import QBrush
        p.setPen(QPen(QBrush(rim),2.5));p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(center,r,r)
        n=23;step=r*1.42/n
        for i in range(n):
            pos=(i-(n-1)/2)*step;env=math.sin(math.pi*(i+1)/(n+1));shape=.28+.72*abs(math.sin(i*.65+self.phase)*math.cos(i*.17-self.phase*.5));amp=r*(.07+.10*env+min(.62,self.smooth*8)*shape*env)
            c=QColor('#f6e8ff' if i<n*.65 else '#fac4e8');c.setAlpha(235 if self.active else 180)
            p.setPen(QPen(c,max(2,step*.42),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawLine(QPointF(cx+pos,cy-amp),QPointF(cx+pos,cy+amp))
        p.end()

class SubtitlePreview(QWidget):
    def __init__(self,owner):
        super().__init__();self.owner=owner;self.setMinimumHeight(190)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);r=QRectF(self.rect()).adjusted(1,1,-1,-1);clip=QPainterPath();clip.addRoundedRect(r,18,18);p.setClipPath(clip)
        sky=QLinearGradient(r.topLeft(),r.bottomRight());sky.setColorAt(0,QColor('#27244e'));sky.setColorAt(.55,QColor('#6571a0'));sky.setColorAt(1,QColor('#d699ae'));p.fillPath(clip,sky)
        w,h=r.width(),r.height()
        for points,c in [([(0,.8),(.24,.25),(.44,.8),(.64,.38),(1,.85),(1,1),(0,1)],'#454563'), ([(0,.9),(.33,.56),(.52,.9),(.75,.53),(1,.8),(1,1),(0,1)],'#252940')]:
            path=QPainterPath(QPointF(points[0][0]*w,points[0][1]*h))
            for x,y in points[1:]:path.lineTo(x*w,y*h)
            path.closeSubpath();p.fillPath(path,QColor(c))
        a=self.owner;pos=a.position.currentData();style=a.subtitle_style.currentData()
        font=QFont('Segoe UI');font.setPixelSize(max(12,min(27,round(a.subtitle_size.value()*.65))));font.setWeight(QFont.Weight(a.subtitle_weight.currentData()))
        from PySide6.QtGui import QFontMetricsF
        fm=QFontMetricsF(font);s=L('Preview phrase');tw=min(w*.94,max(110,fm.horizontalAdvance(s)+28));th=fm.height()+20+(18 if a.original.isChecked() else 0)
        tx=(w-tw)/2;ty=10 if pos=='top' else (h-th)/2 if pos=='center' else h-th-12
        if pos=='custom':tx=(w-tw)*a.subtitle_x.value()/100;ty=(h-th)*a.subtitle_y.value()/100
        rect=QRectF(tx,ty,tw,th);p.setPen(Qt.PenStyle.NoPen)
        if style=='glass':
            c=QColor('#171224');c.setAlpha(round(a.subtitle_opacity.value()*2.55));p.setBrush(c);p.drawRoundedRect(rect,11,11)
        color=QColor(a.subtitle_color.currentData());color.setAlpha(round(a.text_opacity.value()*2.55))
        p.setFont(font);textpath=QPainterPath();textpath.addText(QPointF(tx+(tw-fm.horizontalAdvance(s))/2,ty+10+fm.ascent()),font,s)
        if style in ('outline','shadow'):
            p.setPen(QPen(QColor('#10101b'),max(1,a.subtitle_effect.value()*.7),Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin));p.setBrush(QColor('#10101b'));p.drawPath(textpath.translated(0,2 if style=='shadow' else 0))
        p.fillPath(textpath,color)
        if a.original.isChecked():
            font.setPixelSize(11);p.setFont(font);p.setPen(color);p.drawText(QRectF(tx,ty+th-19,tw,16),Qt.AlignmentFlag.AlignCenter,'Hey, are you ready?')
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
        self.setObjectName('window');self.resize(1240,820);self.setMinimumSize(980,690);self.theme=self.settings.get('theme','dark');self.theme=self.theme if self.theme in PALETTES else 'dark';self.icon_widgets=[];self.nav=[]
        shell=QVBoxLayout(self);shell.setContentsMargins(1,1,1,1);shell.setSpacing(0);shell.addWidget(TitleBar(self));body=QWidget();shell.addWidget(body,1);outer=QHBoxLayout(body);outer.setContentsMargins(15,13,15,15);outer.setSpacing(14)
        sidebar=QFrame();sidebar.setObjectName('sidebar');sidebar.setFixedWidth(212);side=QVBoxLayout(sidebar);side.setContentsMargins(16,25,16,16);side.setSpacing(7);outer.addWidget(sidebar)
        brandrow=QHBoxLayout();self.brand_icon=QLabel();self.brand_icon.setFixedSize(38,38);brandrow.addWidget(self.brand_icon);brandrow.addWidget(label('bridge.','brand'));brandrow.addStretch();side.addLayout(brandrow);side.addWidget(label('STUDIO  /  '+L('Local translation'),'tiny'));side.addSpacing(27);side.addWidget(label(L('WORKSPACE'),'navCaption'))
        self.tabs=QStackedWidget();self.nav_group=QButtonGroup(self);self.nav_group.setExclusive(True)
        for i,(name,ico) in enumerate([(L('Голос'),'voice'),(L('Переписка'),'text'),(L('Настройки'),'settings'),(L('Субтитры'),'scan')]):
            b=button(name,'nav',lambda checked=False,n=i:self.navigate(n));b.setCheckable(True);b.setIconSize(QSize(19,19));self.nav_group.addButton(b,i);self.nav.append((b,ico));side.addWidget(b)
        self.nav[0][0].setChecked(True);side.addStretch();info=QFrame();info.setObjectName('sideInfo');inf=QVBoxLayout(info);inf.setContentsMargins(12,12,12,12);inf.setSpacing(5);inf.addWidget(label('●  '+L('Local · private'),'good'));inf.addWidget(label(L('No cloud. No limits.'),'tiny',True));inf.addWidget(label('Bridge '+VERSION,'tiny'));side.addWidget(info);self.theme_btn=button(L('Светлая тема'),'quiet',self.toggle_theme);side.addWidget(self.theme_btn)
        content=QWidget();root=QVBoxLayout(content);root.setContentsMargins(6,5,7,3);root.setSpacing(10);outer.addWidget(content,1);root.addWidget(self.tabs,1)
        self.build_voice();self.build_text();self.build_settings();self.build_subtitles();self.tabs.currentChanged.connect(self.sync_nav)
        footer=QFrame();footer.setObjectName('footer');fl=QHBoxLayout(footer);fl.setContentsMargins(13,9,13,9);self.status=label(L('Готов к запуску'),'status',True);self.status.setMinimumHeight(26);fl.addWidget(self.status,1);fl.addWidget(QSizeGrip(self));root.addWidget(footer)
        self.apply_theme();self.update_voice_ui()
    def decorated(self,b,ico):
        self.icon_widgets.append((b,ico));b.setIconSize(QSize(17,17));return b
    def navigate(self,i):
        if i!=self.tabs.currentIndex():self.tabs.setCurrentIndex(i)
    def sync_nav(self,i):
        for j,(b,ico) in enumerate(self.nav):b.setChecked(i==j);b.setIcon(icon(ico,self.nav_color(j,i==j)))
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
    def nav_color(self,i,active):
        if self.theme=='light':return PALETTES['light']['accent'] if active else PALETTES['light']['muted']
        return ['#c5adff','#f2a6d9','#9bc7ff','#9be6d6'][i]
    def apply_theme(self):
        p=PALETTES[self.theme];self.wave.palette_data=p;self.wave.update();self.setStyleSheet(stylesheet(p));self.update();self.brand_icon.setPixmap(icon('logo',p['accent'],32).pixmap(32,32));self.theme_btn.setText(L('Светлая тема') if self.theme=='dark' else L('Тёмная тема'));self.theme_btn.setIcon(icon('sun' if self.theme=='dark' else 'moon',p['muted']));
        for i,(b,ico) in enumerate(self.nav):b.setIcon(icon(ico,self.nav_color(i,i==self.tabs.currentIndex())))
        for b,ico in self.icon_widgets:b.setIcon(icon(ico,p['muted']))
        for t in (self.history,):t.palette_data=p;t.render_entries()
    def toggle_theme(self):
        self.theme='light' if self.theme=='dark' else 'dark';self.apply_theme()
    def build_voice(self):
        w,l=page();l.setSpacing(12)
        head=QHBoxLayout();titles=QVBoxLayout();titles.setSpacing(2);titles.addWidget(label(L('Голос'),'pageTitle'));titles.addWidget(label(L('Real-time translation, right where you play.'),'muted'));head.addLayout(titles,1);head.addWidget(label('●  '+L('Offline'),'good'));l.addLayout(head)
        hero=QFrame();hero.setObjectName('hero');hl=QHBoxLayout(hero);hl.setContentsMargins(24,16,22,16);hl.setSpacing(18)
        left=QVBoxLayout();left.setSpacing(7);left.addWidget(label('BRIDGE  /  LIVE','eyebrow'));left.addWidget(label(L('Speak without borders.'),'heroTitle',True));left.addWidget(label(L('Translate Discord, games or videos on your device.'),'muted',True));self.voice_state=label(L('Выключен'),'good');left.addWidget(self.voice_state);left.addStretch()
        self.voice_btn=button(L('Начать'),'primary',self.toggle_voice);self.voice_btn.setMinimumHeight(48);self.voice_btn.setIcon(icon('play','#241135',18));left.addWidget(self.voice_btn)
        hl.addLayout(left,5);self.wave=Wave();hl.addWidget(self.wave,4);l.addWidget(hero)
        controls=QHBoxLayout();controls.setSpacing(12)
        lang,ll=panel();ll.setContentsMargins(18,15,18,15);ll.setSpacing(10);ll.addWidget(label(L('Languages'),'sectionTitle'))
        r=QHBoxLayout();r.setSpacing(7);self.source=language_combo(self.settings.get('source','ru' if EN else 'en'),True);self.target=language_combo(self.settings.get('target','en' if EN else 'ru'));r.addWidget(self.source,1);self.swap_voice=button('⇄','quiet',lambda:swap_languages(self.source,self.target));self.swap_voice.setFixedWidth(38);r.addWidget(self.swap_voice);r.addWidget(self.target,1);ll.addLayout(r);ll.addWidget(label(L('Source → translation'),'tiny'));ll.addStretch();controls.addWidget(lang,1)
        audio,al=panel();al.setContentsMargins(18,15,18,15);al.setSpacing(8);ar=QHBoxLayout();ar.addWidget(label(L('Audio source'),'sectionTitle'));ar.addStretch();self.refresh=self.decorated(button('','quiet',self.load_devices),'refresh');self.refresh.setFixedSize(32,32);self.refresh.setToolTip(L('Обновить устройства'));ar.addWidget(self.refresh);al.addLayout(ar)
        self.application=QComboBox();self.application.addItem(L('All system audio'),None);self.application.setEnabled(process_audio.supported());al.addWidget(self.application)
        self.device=QComboBox();self.device.addItem(L('Default output'),None);al.addWidget(self.device)
        self.application.currentIndexChanged.connect(lambda _:self.device.setVisible(not self.application.currentData()))
        controls.addWidget(audio,1);l.addLayout(controls)
        stats=QHBoxLayout();stats.setSpacing(10)
        def metric(name,role='metric'):
            c=QFrame();c.setObjectName('metricCard');cl=QVBoxLayout(c);cl.setContentsMargins(14,10,14,10);cl.setSpacing(3);cl.addWidget(label(name,'tiny'));value=label('—',role,True);cl.addWidget(value);stats.addWidget(c,1);return value
        self.latency_value=metric(L('Processing latency'));self.backend_value=metric(L('Active engines'),'metricSmall');self.drop_value=metric(L('Dropped segments'));l.addLayout(stats)
        hist,hh=panel();hh.setContentsMargins(18,12,18,12);hh.setSpacing(8);r=QHBoxLayout();r.addWidget(label(L('Диалог'),'sectionTitle'));r.addStretch();self.show_overlay=Toggle(L('Субтитры'));self.show_overlay.setToolTip(L('Показывать перевод поверх окон'));self.show_overlay.setChecked(self.settings.get('show_overlay',True));r.addWidget(self.show_overlay);clear=self.decorated(button('','quiet'),'trash');clear.setFixedSize(36,34);clear.setToolTip(L('Очистить диалог'));r.addWidget(clear);hh.addLayout(r)
        self.history=Transcript(L('Translations will appear here as you listen.'));self.history.setMinimumHeight(60);clear.clicked.connect(self.history.clear);hh.addWidget(self.history,1);l.addWidget(hist,1);self.meter=label('');self.meter.hide();self.tabs.addWidget(w)
    def build_text(self):
        w,l=page();header(l,'',L('Переписка'),L('Natural messages. Private, local translation.'));p,pl=panel();r=QHBoxLayout();r.setSpacing(22);left=QVBoxLayout();left.setSpacing(12);left.addWidget(label(L('Исходный текст'),'sectionTitle'));self.input=QPlainTextEdit();self.input.setPlaceholderText(L('Введи сообщение…'));left.addWidget(self.input,1);r.addLayout(left,1);right=QVBoxLayout();right.setSpacing(12);right.addWidget(label(L('Перевод'),'sectionTitle'));self.result=QPlainTextEdit();self.result.setReadOnly(True);self.result.setPlaceholderText('');right.addWidget(self.result,1);r.addLayout(right,1);pl.addLayout(r,1)
        r=QHBoxLayout();r.setSpacing(10);self.text_source=language_combo(self.settings.get('text_source','en' if EN else 'ru'),True);self.text_target=language_combo(self.settings.get('text_target','ru' if EN else 'en'));r.addWidget(self.text_source);r.addWidget(button('⇄','quiet',lambda:swap_languages(self.text_source,self.text_target)));r.addWidget(self.text_target);r.addWidget(button(L('Перевести'),'primary',self.translate_box));r.addStretch();self.copy_btn=self.decorated(button(L('Копировать'),fn=self.copy_translation),'copy');r.addWidget(self.copy_btn);pl.addLayout(r);l.addWidget(p,1);self.tabs.addWidget(w)
    def copy_translation(self):
        if self.result.toPlainText():QApplication.clipboard().setText(self.result.toPlainText());self.status.setText(L('Перевод скопирован.'))
    def build_settings(self):
        w,l=page();header(l,'',L('Настройки'),L('Personalize your Bridge experience.'));sc=QScrollArea();sc.setWidgetResizable(True);inner,il=page();sc.setWidget(inner);l.addWidget(sc,1)
        p,pl=panel();pl.addWidget(label(L('Локальные модели'),'sectionTitle'));self.speed=QComboBox();self.speed.addItem(L('Instant'),'fast');self.speed.addItem(L('Balanced'),'balanced');self.speed.addItem(L('Quality'),'quality');self.speed.setCurrentIndex(max(0,self.speed.findData(self.settings.get('speed','balanced'))));self.setting_rows(pl,[(L('Performance'),L('Fast and Balanced: OPUS-MT; Quality: Qwen 7B'),self.speed)]);self.gpu=Toggle(L('Ускорение Whisper через NVIDIA CUDA'));self.gpu.setChecked(self.settings.get('gpu_v6',True));self.threshold=ValueSlider(.001,.08,self.settings.get('threshold',.007),scale=1000);self.setting_rows(pl,[(L('Чувствительность'),L('Меньше = выше чувствительность'),self.threshold)]);pl.addWidget(self.gpu);self.gpu.setToolTip(L('NVIDIA runtime included; compatible driver required. CPU fallback is automatic.'));self.model_btn=button(L('Check local engine'),fn=self.prepare_model);pl.addWidget(self.model_btn);il.addWidget(p)
        p,pl=panel();pl.addWidget(label(L('Диагностика'),'sectionTitle'));self.performance_label=label(L('Start voice translation to measure latency'),'muted',True);pl.addWidget(self.performance_label);pl.addWidget(button(L('Проверить локальный перевод'),fn=lambda:self.manual('Бро, ты сегодня вечером зайдёшь в игру?' if self.target.currentData()=='en' else 'Hey bro, are you hopping on tonight?',self.target.currentData(),False)));pl.addWidget(label(L('Горячие клавиши'),'sectionTitle'));pl.addWidget(label(L('Ctrl+Alt+F7 — английский   ·   F8 — русский   ·   F11 — голос'),'muted',True));il.addWidget(p);p,pl=panel();pl.addWidget(label('Bridge '+VERSION,'sectionTitle'));self.update_btn=button(L('Check for updates'),fn=self.check_updates);pl.addWidget(self.update_btn);self.update_progress=QProgressBar();self.update_progress.setRange(0,100);self.update_progress.hide();pl.addWidget(self.update_progress);il.addWidget(p);il.addWidget(label(L('Local engines: Whisper Small · OPUS-MT INT8 · Qwen 7B')+'\n'+L('Models included. Translation runs offline.'),'tiny',True));il.addStretch();self.tabs.addWidget(w)
    def build_subtitles(self):
        w,l=page();header(l,'',L('Субтитры'),L('Customize the overlay without leaving your game.'))
        sc=QScrollArea();sc.setWidgetResizable(True);inner,il=page();sc.setWidget(inner)
        p,pl=panel();pl.addWidget(label(L('Live preview'),'sectionTitle'))
        self.preview=SubtitlePreview(self);pl.addWidget(self.preview);l.addWidget(p);l.addWidget(sc,1)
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
        for ctrl in (self.subtitle_size,self.subtitle_opacity,self.text_opacity,self.subtitle_effect,self.subtitle_x,self.subtitle_y,self.subtitle_width):ctrl.valueChanged.connect(self.refresh_subtitle_preview)
        self.original.toggled.connect(self.refresh_subtitle_preview);self.refresh_subtitle_preview()
    def refresh_subtitle_preview(self,*_):
        custom=self.position.currentData()=='custom'
        style=self.subtitle_style.currentData()
        for ctrl,visible in ((self.subtitle_x,custom),(self.subtitle_y,custom),(self.subtitle_opacity,style=='glass'),(self.subtitle_effect,style in ('shadow','outline'))):
            ctrl.setting_row.setVisible(visible)
        self.preview.update()

    def setting_rows(self,layout,rows):
        for name,desc,control in rows:
            row=QWidget();r=QHBoxLayout(row);r.setContentsMargins(0,0,0,0);c=QVBoxLayout();c.setSpacing(3);c.addWidget(label(name));control.setToolTip(desc);r.addLayout(c,1);control.setMinimumHeight(38);control.setMinimumWidth(240 if isinstance(control,ValueSlider) else 190);r.addWidget(control);control.setting_row=row;layout.addWidget(row)
    def update_voice_ui(self):
        active=self.voice_stop is not None and not self.voice_stop.is_set();self.wave.active=False;self.wave.level=0
        self.voice_state.setText(L('Подключение…') if active else L('Выключен'));self.voice_btn.setProperty('active',active);self.voice_btn.style().unpolish(self.voice_btn);self.voice_btn.style().polish(self.voice_btn)
        self.voice_btn.setIcon(icon('play' if not active else 'stop','#241135',18))
        if active:self.latency_value.setText('—');self.backend_value.setText('—');self.drop_value.setText('—')
