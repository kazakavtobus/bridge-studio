"""Bridge Studio: native Qt 6 design system, pages, and animated audio visualizer."""
import math, html
from language import L, EN
from runtime import asset_path
import process_audio
from release import VERSION
from pathlib import Path
ASSETS=asset_path('').as_posix()
from PySide6.QtCore import QUrl, Qt, QTimer, QSize, QByteArray, QPropertyAnimation, QEasingCurve, QVariantAnimation, QRectF, QPointF
from PySide6.QtGui import QDesktopServices, QColor, QPainter, QLinearGradient, QRadialGradient, QPen, QPixmap, QIcon, QFont, QTextCursor, QPainterPath, QConicalGradient, QBrush, QFontMetrics
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QWidget,QFrame,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,QGridLayout,QStackedWidget,QComboBox,QCheckBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QTextEdit,QScrollArea,QGraphicsOpacityEffect,QSizePolicy,QButtonGroup,QApplication,QSizeGrip,QSlider,QGraphicsDropShadowEffect,QProgressBar)

PALETTES={
 'dark':dict(bg='#141127',side='#211a39',panel='#241d40',field='#352d55',line='#50436e',text='#fcf8ff',muted='#e0d6ed',dim='#baafd2',accent='#d4a9ff',hover='#4a3970',selected='#593881',primary='#d473ff',onprimary='#ffffff',green='#8ff0b2'),
 'light':dict(bg='#f7f7f9',side='#efeff2',panel='#ffffff',field='#f3f3f6',line='#e3e3e8',text='#19191e',muted='#61616c',dim='#70707a',accent='#6252b5',hover='#e8e8ed',selected='#e4e0f6',primary='#282536',onprimary='#ffffff',green='#207c50')}
ICONS={
 'voice':'<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3M8 22h8"/>',
 'text':'<path d="M4 5h16v12H9l-5 4V5ZM8 9h8M8 13h5"/>',
 'scan':'<path d="M8 3H3v5M16 3h5v5M3 16v5h5m8 0h5v-5M7 10h10M7 14h7"/>',
 'settings':'<path d="M3 6h7m4 0h7M3 12h12m4 0h2M3 18h3m4 0h11"/><circle cx="12" cy="6" r="2"/><circle cx="17" cy="12" r="2"/><circle cx="8" cy="18" r="2"/>',
 'sun':'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2"/>',
 'moon':'<path d="M20 15.5A9 9 0 0 1 8.5 4 9 9 0 1 0 20 15.5Z"/>',
 'copy':'<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
 'refresh':'<path d="M20 7v5h-5M4 17v-5h5M5 9a7 7 0 0 1 12-4l3 4M19 15a7 7 0 0 1-12 4l-3-4"/>',
 'play':'<path d="m9 5 11 7-11 7Z"/>',
 'stop':'<rect x="6" y="6" width="12" height="12" rx="2"/>',
 'bolt':'<path d="M13 2 4 14h7l-1 8 10-13h-7z"/>',
 'layers':'<path d="m12 3 10 5-10 5L2 8z M2 12l10 5 10-5 M2 16l10 5 10-5"/>',
 'alert':'<path d="M10.3 4.5a2 2 0 0 1 3.4 0l8 14a2 2 0 0 1-1.7 3H4a2 2 0 0 1-1.7-3z M12 9v5m0 3v.2"/>',
 'audio':'<path d="M3 10v4m4-8v12m5-15v18m5-15v12m4-8v4"/>',
 'swap':'<path d="M3 7h17l-4-4 M20 17H3l4 4"/>',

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

class MotionButton(QPushButton):
    def __init__(self,text):
        super().__init__(text);self.light=0.;self.motion=QVariantAnimation(self);self.motion.setDuration(240);self.motion.setEasingCurve(QEasingCurve.Type.OutCubic);self.motion.valueChanged.connect(self._step)
    def _step(self,value):self.light=float(value);self.update()
    def animate(self,end):
        self.motion.stop();self.motion.setStartValue(self.light);self.motion.setEndValue(float(end));self.motion.start()
    def enterEvent(self,e):self.animate(1 if self.isEnabled() else 0);super().enterEvent(e)
    def leaveEvent(self,e):self.animate(0);super().leaveEvent(e)
    def mousePressEvent(self,e):self.animate(.15);super().mousePressEvent(e)
    def mouseReleaseEvent(self,e):self.animate(1 if self.underMouse() else 0);super().mouseReleaseEvent(e)
    def paintEvent(self,e):
        super().paintEvent(e)
        if not self.isEnabled() or self.light<.005:return
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r=QRectF(self.rect()).adjusted(1,1,-1,-1);g=QLinearGradient(r.topLeft(),r.bottomRight());g.setColorAt(0,QColor(255,230,255,int(35*self.light)));g.setColorAt(.55,QColor(255,255,255,int(8*self.light)));g.setColorAt(1,QColor(175,161,255,int(18*self.light)))
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(g);p.drawRoundedRect(r,12,12);p.end()

class AccentButton(MotionButton):pass

class GlassFrame(QFrame):
    def __init__(self,role):
        super().__init__();self.setObjectName(role);self.role=role
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r=QRectF(self.rect()).adjusted(.8,.8,-.8,-.8);rad=22 if self.role=='hero' else 17
        path=QPainterPath();path.addRoundedRect(r,rad,rad);dark=getattr(self.window(),'theme','dark')=='dark'
        base=QLinearGradient(r.topLeft(),r.bottomRight())
        stops=((0,(103,78,158,74)),(.48,(45,34,91,105)),(1,(67,42,110,91))) if dark else ((0,(255,255,255,220)),(.5,(255,255,255,185)),(1,(235,225,249,190)))
        if self.role=='controls' and dark:stops=((0,(128,102,184,75)),(.5,(73,61,131,75)),(1,(83,65,136,90)))
        for at,rgba in stops:base.setColorAt(at,QColor(*rgba))
        p.setPen(Qt.PenStyle.NoPen);p.fillPath(path,base)
        p.save();p.setClipPath(path)
        for x,y,col,alpha,scale in ((.05,0,'#e1b5ff',27,.9),(.96,.96,'#856cff',30,.8),(.65,1,'#e54cdb',17,.6)):
            center=QPointF(r.left()+r.width()*x,r.top()+r.height()*y);g=QRadialGradient(center,max(1,r.width()*scale));c=QColor(col);c.setAlpha(alpha if dark else alpha//2);g.setColorAt(0,c);c.setAlpha(0);g.setColorAt(1,c);p.fillPath(path,g)
        p.restore()
        edge=QLinearGradient(r.topLeft(),r.bottomRight())
        for at,rgba in ((0,(216,186,255,96)),(.32,(157,133,224,45)),(.7,(157,133,224,23)),(1,(205,140,246,61))):edge.setColorAt(at,QColor(*rgba) if dark else QColor(145,120,190,65))
        p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QBrush(edge),1.1));p.drawPath(path);p.end()

class PageTransition(QWidget):
    def __init__(self,parent,pixmap):
        super().__init__(parent);self.pixmap=pixmap;self.amount=0.;self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground);self.setGeometry(parent.rect());self.show();self.raise_()
        self.anim=QVariantAnimation(self);self.anim.setDuration(230);self.anim.setStartValue(0.);self.anim.setEndValue(1.);self.anim.setEasingCurve(QEasingCurve.Type.OutCubic);self.anim.valueChanged.connect(self.step);self.anim.finished.connect(self.deleteLater);self.anim.start()
    def step(self,v):self.amount=float(v);self.update()
    def paintEvent(self,e):
        p=QPainter(self);p.setOpacity(1-self.amount);p.drawPixmap(QPointF(-8*self.amount,0),self.pixmap);p.end()

class Toggle(QCheckBox):
    def __init__(self,text):
        super().__init__(text);self.setCursor(Qt.CursorShape.PointingHandCursor);self.setMinimumHeight(32)
        self.progress=float(self.isChecked())
        self.anim=QVariantAnimation(self);self.anim.setDuration(235);self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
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
    b=AccentButton(text) if role=='primary' else MotionButton(text);b.setObjectName(role);b.setCursor(Qt.CursorShape.PointingHandCursor);b.setMinimumHeight(40)
    if fn:b.clicked.connect(fn)
    return b

def panel():
    w=GlassFrame('panel');l=QVBoxLayout(w);l.setContentsMargins(24,22,24,22);l.setSpacing(16);return w,l

def page():
    w=QWidget();l=QVBoxLayout(w);l.setContentsMargins(0,0,0,0);l.setSpacing(20);return w,l

def header(l,kicker,title,desc):
    l.addWidget(label(title,'pageTitle'))
    if desc:l.addWidget(label(desc,'muted',True))

def stylesheet(p):
    return f'''
    QWidget {{background:transparent;color:{p['text']};font-family:"Segoe UI Variable","Segoe UI";font-size:16px;}}
    QWidget#window {{background:transparent;}}
    QFrame#titlebar {{background:transparent;border-bottom:1px solid {p['line']};border-top-left-radius:20px;border-top-right-radius:20px;}} QPushButton#windowButton,QPushButton#windowClose {{background:transparent;border:0;padding:0;font-size:19px;}} QPushButton#windowButton:hover {{background:{p['hover']};}} QPushButton#windowClose:hover {{background:#c42b3d;color:white;}}
    QFrame#sidebar {{background:transparent;border:0;}}
    QFrame#panel {{background:transparent;border:0;}}
    QFrame#footer {{background:{p['side']};border:1px solid {p['line']};border-radius:12px;}}
    QLabel#brand {{font-size:31px;font-weight:700;}}
    QLabel#heroTitle {{font-size:38px;font-weight:700;}}
    QLabel#heroDesc {{font-size:17px;color:{p['muted']};}}
    QLabel#pill {{font-size:14px;font-weight:500;color:{p['muted']};border:0;border-radius:15px;padding:7px 13px;background:{p['selected']};}}
    QLabel#controlLabel {{font-size:15px;color:{p['muted']};font-weight:500;}}
    QFrame#controls {{background:transparent;border:0;}}
    QFrame#dialog {{background:transparent;border:0;}}
    QFrame#dialogHeader {{background:transparent;border-bottom:1px solid {p['line']};border-top-left-radius:17px;border-top-right-radius:17px;}}
    QLabel#sourceBubble {{background:{p['field']};border:0;border-radius:10px;padding:10px 13px;font-size:16px;}}
    QLabel#targetBubble {{background:{'rgba(112,38,121,125)' if p is PALETTES['dark'] else '#f1e3fa'};border:0;border-radius:10px;padding:10px 13px;font-size:16px;}}
    QLabel#sourceTag {{background:{'#383478' if p is PALETTES['dark'] else '#e2e4ff'};border-radius:8px;color:{'#e3dfff' if p is PALETTES['dark'] else '#433c86'};font-size:12px;font-weight:700;padding:5px;}}
    QLabel#targetTag {{background:{'#763476' if p is PALETTES['dark'] else '#f0d7ef'};border-radius:8px;color:{'#ffe2ff' if p is PALETTES['dark'] else '#753c75'};font-size:12px;font-weight:700;padding:5px;}}
    QLabel#metric {{font-size:28px;font-weight:650;}}
    QLabel#metricLabel {{font-size:15px;font-weight:500;color:{p['muted']};}}
    QLabel#emptyTitle {{font-size:17px;color:{p['muted']};}}
    QLabel#emptyHint {{font-size:14px;color:{p['dim']};}}
    QLabel#metricSmall {{font-size:17px;font-weight:600;}}
    QFrame#hero {{background:transparent;border:0;}}
    QFrame#metricCard {{background:transparent;border:0;}}
    QFrame#sideInfo {{background:transparent;border:0;}}
    QLabel#navCaption {{font-size:10px;font-weight:700;color:{p['dim']};}}
    QLabel#eyebrow {{font-size:11px;font-weight:700;color:{p['accent']};}}
    QLabel#pageTitle {{font-size:34px;font-weight:650;}}
    QLabel#sectionTitle {{font-size:20px;font-weight:650;}}
    QLabel#muted {{color:{p['muted']};font-size:15px;}}
    QLabel#tiny {{color:{p['dim']};font-size:13px;}}
    QLabel#good {{color:{p['green']};font-size:14px;font-weight:500;}}
    QLabel#status {{color:{p['muted']};font-size:14px;}}
    QPushButton {{background:{p['field']};border:1px solid {p['line']};border-radius:9px;padding:8px 14px;font-weight:500;}}
    QPushButton:hover {{background:{p['hover']};border-color:{p['dim']};}}
    QPushButton:pressed {{background:{p['selected']};}}
    QPushButton:disabled {{color:{p['dim']};border-color:{p['line']};background:{p['field']};}}
    QPushButton#primary {{background:qlineargradient(x1:0,y1:1,x2:1,y2:0,stop:0 #7548f3,stop:0.53 #bd4df1,stop:1 #f33cab);color:white;border:1px solid #f5b5ff;font-size:18px;font-weight:650;border-radius:13px;padding:10px 18px;}}
    QPushButton#primary:hover {{border-color:#f5b5ff;}}
    QPushButton#primary[active="true"] {{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #ffc1df,stop:1 #f294b4);color:#441831;border-color:#ffc1df;}}
    QProgressBar {{background:{p['field']};border:1px solid {p['line']};border-radius:7px;min-height:12px;text-align:center;}} QProgressBar::chunk {{border-radius:6px;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #9c7dff,stop:1 #e7a5e8);}}
    QPushButton#primary:disabled {{background:{p['hover']};color:{p['dim']};border-color:{p['line']};}}
    QPushButton#nav {{text-align:left;background:transparent;border:1px solid transparent;color:{p['muted']};padding:13px 15px;font-size:17px;font-weight:500;border-radius:13px;}}
    QPushButton#nav:hover {{color:{p['text']};}}
    QPushButton#nav:checked {{background:{'qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #a13aa6,stop:0.55 #7e43cb,stop:1 #6041c2)' if p is PALETTES['dark'] else '#e8d9ff'};border:1px solid {p['line']};color:{p['text']};}}
    QTextEdit#transcript {{background:transparent;border:0;padding:0;}}
    QFrame#footer {{background:transparent;border:0;}}
    QPushButton#quiet {{background:transparent;border:1px solid transparent;color:{p['muted']};}}
    QPushButton#quiet:hover {{background:{p['hover']};color:{p['text']};}}
    QComboBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QTextEdit {{background:{p['field']};border:1px solid {p['line']};border-radius:12px;padding:10px 13px;font-size:16px;selection-background-color:{p['accent']};selection-color:{p['onprimary']};}}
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
    stops=((0,'#271a49'),(.48,'#171334'),(1,'#261640')) if dark else ((0,'#eae2f8'),(.52,'#f9f7fe'),(1,'#f2e3f4'))
    for at,c in stops:grad.setColorAt(at,QColor(c))
    p.setPen(Qt.PenStyle.NoPen);p.fillPath(path,grad)
    p.save();p.setClipPath(path)
    for cx,cy,extent,color,alpha in ((.13,.05,.56,'#ac4ce2',70),(.88,.16,.56,'#4858e7',64),(.08,.78,.55,'#6250d9',48),(.82,.98,.62,'#be50da',57)):
        glow=QRadialGradient(QPointF(rect.width()*cx,rect.height()*cy),max(1,rect.width()*extent))
        c=QColor(color);c.setAlpha(alpha if dark else alpha//2);glow.setColorAt(0,c);c.setAlpha(0);glow.setColorAt(1,c);p.fillPath(path,glow)
    p.restore();p.setBrush(Qt.BrushStyle.NoBrush);rim=QLinearGradient(rect.topLeft(),rect.bottomRight());rim.setColorAt(0,QColor('#76578e' if dark else '#cfc2e0'));rim.setColorAt(.5,QColor('#4f3d67' if dark else '#e2d7ef'));rim.setColorAt(1,QColor('#8c5287' if dark else '#cfc2e0'));p.setPen(QPen(QBrush(rim),1.5));p.drawPath(path)

class Wave(QWidget):
    """Cached, layered glass artwork; only the real-time waveform is repainted."""
    def __init__(self):
        super().__init__();self.setMinimumSize(235,205);self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        self.level=0.;self.smooth=0.;self.phase=0.;self.active=False;self.palette_data=PALETTES['dark'];self.cache=None;self.cache_key=None;self.hero_art=QPixmap(str(asset_path('bridge-hero.webp')))
        self.setAccessibleName(L('Уровень звука'));self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(33)
    def tick(self):
        if not self.isVisible() or (not self.active and self.smooth<.0001):return
        self.phase+=.12;self.smooth=self.smooth*.73+(self.level if self.active else 0)*.27;self.update()
    def geometry_values(self):
        w,h=self.width(),self.height();return w,h,w*.52,h*.49,min(w*.27,h*.40)
    def artwork(self):
        w,h,cx,cy,r=self.geometry_values();dpr=self.devicePixelRatioF()
        pix=QPixmap(max(1,round(w*dpr)),max(1,round(h*dpr)));pix.setDevicePixelRatio(dpr);pix.fill(Qt.GlobalColor.transparent)
        p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setPen(Qt.PenStyle.NoPen)
        if not self.hero_art.isNull():
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            iw,ih=self.hero_art.width(),self.hero_art.height();scale=min(w/iw,(h-12)/ih);dw,dh=iw*scale,ih*scale
            p.drawPixmap(QRectF((w-dw)/2,(h-dh)/2,dw,dh),self.hero_art,QRectF(0,0,iw,ih))
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
            # Feather relative to the actual contained image, not its widget.
            x0=(w-dw)/2;y0=(h-dh)/2
            mask=QLinearGradient(x0,0,x0+dw,0)
            for at,a in ((0,0),(.05,32),(.11,130),(.22,255),(.78,255),(.89,130),(.95,32),(1,0)):mask.setColorAt(at,QColor(0,0,0,a))
            p.fillRect(QRectF(0,0,w,h),mask)
            mask=QLinearGradient(0,y0,0,y0+dh)
            for at,a in ((0,0),(.04,50),(.10,200),(.16,255),(.84,255),(.91,190),(.96,55),(1,0)):mask.setColorAt(at,QColor(0,0,0,a))
            p.fillRect(QRectF(0,0,w,h),mask)
            p.end();return pix
        center=QPointF(cx,cy)
        def halo(x,y,rad,col,alpha):
            gr=QRadialGradient(QPointF(x,y),max(1,rad));c=QColor(col);c.setAlpha(alpha);gr.setColorAt(0,c);c.setAlpha(0);gr.setColorAt(1,c);p.setBrush(gr);p.drawEllipse(QPointF(x,y),rad,rad)
        halo(cx-r*.55,cy,r*1.9,'#e53dd8',145);halo(cx+r*.7,cy,r*1.85,'#4055fa',120)
        # Multiple translucent ribbons, crossing the glass orb.
        for j in range(3):
            band=QPainterPath();points=[]
            for i in range(101):
                x=w*i/100;y=cy+h*.20*math.sin(i/100*math.pi*3.1+j*.74)+h*.05*math.sin(i/100*math.pi*6+j)
                points.append((x,y))
            band.moveTo(*points[0])
            for x,y in points[1:]:band.lineTo(x,y)
            for x,y in reversed(points):band.lineTo(x,y+max(2,h*.11-j*3))
            band.closeSubpath()
            g=QLinearGradient(0,0,w,h);g.setColorAt(0,QColor(232,54,201,0));g.setColorAt(.32,QColor(240,58,214,130-j*25));g.setColorAt(.68,QColor(104,95,250,115-j*20));g.setColorAt(1,QColor(112,181,255,30))
            p.fillPath(band,g)
            edge=QPainterPath();edge.moveTo(*points[0])
            for x,y in points[1:]:edge.lineTo(x,y)
            p.setPen(QPen(QBrush(g),1.4));p.drawPath(edge);p.setPen(Qt.PenStyle.NoPen)
        for k in range(3):
            c=QColor('#c17cff');c.setAlpha(45-k*10);p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(c,1.3));p.drawEllipse(QRectF(cx-r*(1.15+k*.12),cy+r*.89,r*(2.3+k*.24),r*.22+k*3))
        p.setPen(Qt.PenStyle.NoPen);halo(cx,cy,r*1.2,'#ac53ff',95)
        face=QRadialGradient(QPointF(cx-r*.36,cy-r*.44),r*1.85)
        for at,c in [(0,'#9572e1'),(.15,'#56318f'),(.40,'#26104f'),(.69,'#1e145e'),(.90,'#6b38aa'),(1,'#e87cff')]:face.setColorAt(at,QColor(c))
        p.setBrush(face);p.drawEllipse(center,r,r)
        orb=QPainterPath();orb.addEllipse(center,r,r);p.save();p.setClipPath(orb)
        halo(cx-r*.82,cy+r*.12,r*1.1,'#f449df',195);halo(cx+r*.8,cy+r*.12,r*1.03,'#4289ff',190);halo(cx-r*.25,cy-r*.86,r*.72,'#bdb1ff',130)
        gloss=QLinearGradient(cx-r,cy-r,cx+r*.2,cy+r*.1);gloss.setColorAt(0,QColor(255,255,255,150));gloss.setColorAt(.48,QColor(206,182,255,32));gloss.setColorAt(1,QColor(255,255,255,0))
        p.setBrush(gloss);p.drawEllipse(QRectF(cx-r*.88,cy-r*.93,r*1.5,r*.84));p.restore()
        rim=QConicalGradient(center,24)
        for at,c in [(0,'#8bd5ff'),(.2,'#806cff'),(.38,'#f5d2ff'),(.51,'#ff61df'),(.68,'#fcb0ff'),(.86,'#6052e8'),(1,'#8bd5ff')]:rim.setColorAt(at,QColor(c))
        p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QBrush(rim),max(1.7,r*.045)));p.drawEllipse(center,r,r)
        p.setPen(QPen(QColor(240,195,255,80),1));p.drawEllipse(center,r*.93,r*.93);p.end();return pix
    def paintEvent(self,event):
        key=(self.width(),self.height(),self.devicePixelRatioF())
        if self.cache_key!=key:self.cache=self.artwork();self.cache_key=key
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.drawPixmap(0,0,self.cache)
        w,h,cx,cy,r=self.geometry_values()
        if not self.hero_art.isNull():
            if self.active:
                # Artwork is static; only the separate meter represents live RMS.
                level=max(0,min(1,self.smooth*8));iw,ih=self.hero_art.width(),self.hero_art.height();scale=min(w/iw,(h-12)/ih);ox=(w-iw*scale)/2+iw*scale*.38;oy=h*.50
                glow=QRadialGradient(QPointF(ox,oy),h*.58);glow.setColorAt(0,QColor(217,85,255,round(46*level)));glow.setColorAt(1,QColor(217,85,255,0));p.setPen(Qt.PenStyle.NoPen);p.setBrush(glow);p.drawEllipse(QPointF(ox,oy),h*.58,h*.58)
                for i in range(12):
                    c=QColor('#e5b4ff' if i<round(level*12) else '#51406d');p.setBrush(c);p.drawRoundedRect(QRectF(w-78+i*5,h-23,3,7+i*.65),1.5,1.5)
            p.end();return
        n=25;step=r*1.52/n
        for i in range(n):
            pos=(i-(n-1)/2)*step;env=math.sin(math.pi*(i+1)/(n+1))**1.25
            shape=.2+.8*abs(math.sin(i*.72+self.phase)*math.cos(i*.19-self.phase*.6))
            amp=r*(.045+env*(.16+.25*shape+min(.4,self.smooth*6)*shape))
            t=i/(n-1);c=QColor.fromRgbF(1-t*.58,.30+t*.49,.93+t*.07)
            for width,alpha in ((step*1.5,35),(step*.92,80),(max(1.7,step*.42),255)):
                c.setAlpha(alpha);p.setPen(QPen(c,width,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap));p.drawLine(QPointF(cx+pos,cy-amp),QPointF(cx+pos,cy+amp))
        p.end()

class SidebarArt(QWidget):
    def __init__(self):
        super().__init__();self.setMinimumHeight(36);self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
    def paintEvent(self,event):
        if getattr(self.window(),'theme','dark')!='dark':return
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);w,h=self.width(),self.height()
        for j in range(3):
            path=QPainterPath(QPointF(0,h*.84+j*12));path.cubicTo(w*.44,h*.8,w*.60,h*.19,w,h*.15+j*17);path.lineTo(w,h*.30+j*17);path.cubicTo(w*.54,h*.42,w*.41,h*.94,0,h*.98+j*7);path.closeSubpath()
            g=QLinearGradient(0,h,w,0);g.setColorAt(0,QColor(239,53,193,10));g.setColorAt(.5,QColor(221,52,207,90-j*20));g.setColorAt(1,QColor(119,65,247,35));p.fillPath(path,g)
        p.end()

class Sparkline(QWidget):
    def __init__(self,color):
        super().__init__();self.color=color;self.values=[];self.setFixedSize(60,38)
    def append(self,value):
        self.values=(self.values+[float(value)])[-24:];self.update()
    def reset(self):
        self.values=[];self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if len(self.values)>1:
            lo=min(self.values);hi=max(self.values);pts=[QPointF(2+i*(self.width()-4)/(len(self.values)-1),self.height()-5-(v-lo)/max(1,hi-lo)*(self.height()-10)) for i,v in enumerate(self.values)]
            path=QPainterPath(pts[0])
            for pt in pts[1:]:path.lineTo(pt)
            c=QColor(self.color);c.setAlpha(50);p.setPen(QPen(c,5));p.drawPath(path);p.setPen(QPen(QColor(self.color),1.7));p.drawPath(path)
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

class Transcript(QScrollArea):
    def __init__(self,placeholder):
        super().__init__();self.setObjectName('transcript');self.setWidgetResizable(True);self.entries=[];self.widgets=[];self.palette_data=PALETTES['dark']
        self.body=QWidget();self.rows=QVBoxLayout(self.body);self.rows.setContentsMargins(0,0,6,0);self.rows.setSpacing(6)
        self.empty=QWidget();el=QVBoxLayout(self.empty);el.setContentsMargins(12,20,12,20);el.setSpacing(14);el.addStretch(1);self.empty_icon=QLabel();self.empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter);self.empty_icon.setPixmap(icon('text','#a593ba',50).pixmap(50,50));el.addWidget(self.empty_icon);msg=label(placeholder,'emptyTitle',True);msg.setAlignment(Qt.AlignmentFlag.AlignCenter);el.addWidget(msg);el.addStretch(1);self.rows.addWidget(self.empty,1);self.tail=QWidget();self.tail.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Expanding);self.tail.hide();self.rows.addWidget(self.tail,1)
        self.setWidget(self.body)
    def _line(self,stamp,txt,language,translated):
        row=QWidget();r=QHBoxLayout(row);r.setContentsMargins(0,0,0,0);r.setSpacing(9)
        tag=label(language.upper(),'targetTag' if translated else 'sourceTag');tag.setFixedWidth(40);tag.setAlignment(Qt.AlignmentFlag.AlignCenter);r.addWidget(tag)
        mark=QLabel();mark.setPixmap(icon('audio','#f2a0ed' if translated else '#9fa9ff',16).pixmap(16,16));r.addWidget(mark)
        time=label(stamp,'tiny');time.setFixedWidth(65);r.addWidget(time)
        bubble=label(txt,'targetBubble' if translated else 'sourceBubble',True);bubble.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);r.addWidget(bubble,1)
        return row
    def add_entry(self,stamp,src,dst,source=None,target=None):
        target=target or ('ru' if any('\u0400'<=c<='\u04ff' for c in dst) else 'en')
        source=source or ('ru' if any('\u0400'<=c<='\u04ff' for c in src) else 'en')
        self.entries.append((stamp,src,dst,source,target));self.empty.hide();self.tail.show()
        group=QWidget();l=QVBoxLayout(group);l.setContentsMargins(0,0,0,6);l.setSpacing(5);l.addWidget(self._line(stamp,src,source,False));l.addWidget(self._line(stamp,dst,target,True))
        self.rows.insertWidget(self.rows.count()-1,group);self.widgets.append(group)
        if len(self.entries)>150:
            self.entries.pop(0);old=self.widgets.pop(0);self.rows.removeWidget(old);old.deleteLater()
        QTimer.singleShot(0,self.scroll_end)
    def scroll_end(self):self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())
    def render_entries(self):self.empty_icon.setPixmap(icon('text',self.palette_data['dim'],50).pixmap(50,50));self.update()
    def copy_all(self):
        if self.entries:QApplication.clipboard().setText('\n\n'.join(f'{stamp}\n{src}\n{dst}' for stamp,src,dst,_,_ in self.entries))
    def clear(self):
        self.entries=[]
        for w in self.widgets:self.rows.removeWidget(w);w.deleteLater()
        self.widgets=[];self.tail.hide();self.empty.show()

class TitleBar(QFrame):
    def __init__(self,window):
        super().__init__();self.window=window;self.setObjectName('titlebar');self.setFixedHeight(45)
        l=QHBoxLayout(self);l.setContentsMargins(15,0,6,0);l.setSpacing(3)
        logo=QLabel();logo.setPixmap(QIcon(str(asset_path('bridge.ico'))).pixmap(20,20));l.addWidget(logo);l.addWidget(label('Bridge Studio','muted'));l.addStretch()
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
    c=QComboBox();c.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);c.setMinimumContentsLength(8)
    if auto:c.addItem(L('Auto / Авто'),None)
    c.addItem('English','en');c.addItem('Русский','ru');c.setCurrentIndex(max(0,c.findData(value)));return c

def swap_languages(a,b):
    x,y=a.currentData(),b.currentData()
    if x is None:x='en' if y=='ru' else 'ru'
    a.setCurrentIndex(a.findData(y));b.setCurrentIndex(b.findData(x))

class StudioUI:
    def ui(self):
        self.setObjectName('window');self.resize(1320,830);self.setMinimumSize(1100,730);self.theme=self.settings.get('theme','dark');self.theme=self.theme if self.theme in PALETTES else 'dark';self.icon_widgets=[];self.nav=[]
        shell=QVBoxLayout(self);shell.setContentsMargins(1,1,1,1);shell.setSpacing(0);shell.addWidget(TitleBar(self));body=QWidget();shell.addWidget(body,1);outer=QHBoxLayout(body);outer.setContentsMargins(12,10,12,12);outer.setSpacing(18)
        sidebar=GlassFrame('sidebar');sidebar.setFixedWidth(224);side=QVBoxLayout(sidebar);side.setContentsMargins(17,25,17,17);side.setSpacing(9);outer.addWidget(sidebar)
        brandrow=QHBoxLayout();self.brand_icon=QLabel();self.brand_icon.setFixedSize(48,48);brandrow.addWidget(self.brand_icon);brandrow.addWidget(label('bridge.','brand'));brandrow.addStretch();side.addLayout(brandrow);side.addSpacing(25)
        self.tabs=QStackedWidget();self.nav_group=QButtonGroup(self);self.nav_group.setExclusive(True)
        for i,(name,ico) in enumerate([(L('Голос'),'voice'),(L('Переписка'),'text'),(L('Настройки'),'settings'),(L('Субтитры'),'scan')]):
            b=button(name,'nav',lambda checked=False,n=i:self.navigate(n));b.setCheckable(True);b.setIconSize(QSize(22,22));b.setMinimumHeight(49);self.nav_group.addButton(b,i);self.nav.append((b,ico));side.addWidget(b)
        self.nav[0][0].setChecked(True);side.addStretch();info=GlassFrame('sideInfo');inf=QVBoxLayout(info);inf.setContentsMargins(12,12,12,12);inf.setSpacing(5);inf.addWidget(label('●  '+L('Local · private'),'good'));side.addWidget(info);side.addWidget(label('Bridge '+VERSION,'tiny'),0,Qt.AlignmentFlag.AlignHCenter);self.theme_btn=button(L('Светлая тема'),'quiet',self.toggle_theme);side.addWidget(self.theme_btn)
        content=QWidget();root=QVBoxLayout(content);root.setContentsMargins(6,5,7,3);root.setSpacing(10);outer.addWidget(content,1);root.addWidget(self.tabs,1)
        self.build_voice();self.build_text();self.build_settings();self.build_subtitles();self.tabs.currentChanged.connect(self.sync_nav)
        footer=QFrame();footer.setObjectName('footer');fl=QHBoxLayout(footer);fl.setContentsMargins(13,9,13,9);self.status=label(L('Готов к запуску'),'status',True);self.status.setMinimumHeight(26);fl.addWidget(self.status,1);fl.addWidget(QSizeGrip(self));root.addWidget(footer)
        self.apply_theme();self.update_voice_ui()
    def decorated(self,b,ico):
        self.icon_widgets.append((b,ico));b.setIconSize(QSize(20,20));return b
    def navigate(self,i):
        if i==self.tabs.currentIndex():return
        for overlay in self.tabs.findChildren(PageTransition):overlay.hide();overlay.deleteLater()
        old=self.tabs.currentWidget().grab();self.tabs.setCurrentIndex(i);PageTransition(self.tabs,old)
    def sync_nav(self,i):
        for j,(b,ico) in enumerate(self.nav):b.setChecked(i==j);b.setIcon(icon(ico,self.nav_color(j,i==j)))
    def nav_color(self,i,active):
        if self.theme=='light':return PALETTES['light']['accent'] if active else PALETTES['light']['muted']
        return '#ffffff' if active else ['#c5adff','#e1b4ef','#bdc6ff','#c3b7eb'][i]
    def apply_theme(self):
        p=PALETTES[self.theme];self.wave.palette_data=p;self.wave.cache_key=None;self.wave.update();self.setStyleSheet(stylesheet(p));self.update();self.brand_icon.setPixmap(QIcon(str(asset_path('bridge-logo.svg'))).pixmap(46,46));self.theme_btn.setText(L('Светлая тема') if self.theme=='dark' else L('Тёмная тема'));self.theme_btn.setIcon(icon('sun' if self.theme=='dark' else 'moon',p['muted']));
        for i,(b,ico) in enumerate(self.nav):b.setIcon(icon(ico,self.nav_color(i,i==self.tabs.currentIndex())))
        for b,ico in self.icon_widgets:b.setIcon(icon(ico,p['muted']))
        for t in (self.history,):t.palette_data=p;t.render_entries()
    def toggle_theme(self):
        self.theme='light' if self.theme=='dark' else 'dark';self.apply_theme()
    def build_voice(self):
        w,l=page();l.setSpacing(17)
        hero=GlassFrame('hero');hl=QVBoxLayout(hero);hl.setContentsMargins(17,12,17,17);hl.setSpacing(8)
        banner=QHBoxLayout();banner.setContentsMargins(15,0,3,0);banner.setSpacing(12)
        left=QVBoxLayout();left.setSpacing(10);left.addStretch(1)
        pill=label('ϟ  '+L('Real-time voice translation'),'pill');left.addWidget(pill,0,Qt.AlignmentFlag.AlignLeft)
        left.addWidget(label(L('Voice translation'),'heroTitle',True));left.addWidget(label(L('Hear your friends in your language. Bridge translates audio into live subtitles.'),'heroDesc',True))
        self.voice_state=label(L('Выключен'),'muted');self.voice_state.hide();left.addStretch(1)
        banner.addLayout(left,5);self.wave=Wave();self.wave.setMaximumHeight(250);banner.addWidget(self.wave,6);hl.addLayout(banner)
        controls=GlassFrame('controls');cl=QHBoxLayout(controls);cl.setContentsMargins(13,12,13,13);cl.setSpacing(10)
        def field(title,widget,stretch=1):
            box=QVBoxLayout();box.setSpacing(6);box.addWidget(label(L(title),'controlLabel'));widget.setMinimumHeight(48);widget.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);box.addWidget(widget);cl.addLayout(box,stretch)
        self.source=language_combo(self.settings.get('source','ru' if EN else 'en'),True);self.target=language_combo(self.settings.get('target','en' if EN else 'ru'))
        field('From language',self.source)
        self.swap_voice=self.decorated(button('','quiet',lambda:swap_languages(self.source,self.target)),'swap');self.swap_voice.setFixedSize(39,48);self.swap_voice.setToolTip(L('Swap languages'));cl.addWidget(self.swap_voice,0,Qt.AlignmentFlag.AlignBottom)
        field('To language',self.target)
        self.application=QComboBox();self.application.addItem(icon('audio','#d3b1ff',16),L('All system audio'),None);self.application.setEnabled(process_audio.supported());self.application.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);self.application.setMinimumContentsLength(12);field('Audio source',self.application,2)
        self.refresh=self.decorated(button('','quiet',self.load_devices),'refresh');self.refresh.setFixedSize(36,48);self.refresh.setToolTip(L('Обновить устройства'));cl.addWidget(self.refresh,0,Qt.AlignmentFlag.AlignBottom)
        self.device=QComboBox();self.device.addItem(L('Default output'),None);self.application.currentIndexChanged.connect(lambda _:self.sync_capture_device())
        self.voice_btn=button(L('Начать'),'primary',self.toggle_voice);self.voice_btn.setMinimumSize(132,48);cl.addWidget(self.voice_btn,0,Qt.AlignmentFlag.AlignBottom)
        hl.addWidget(controls);l.addWidget(hero)
        stats=QHBoxLayout();stats.setSpacing(12)
        def metric(name,ico,color,role='metric',chart=False):
            card=GlassFrame('metricCard');r=QHBoxLayout(card);r.setContentsMargins(15,14,15,14);r.setSpacing(12)
            tile=QLabel();tile.setPixmap(icon(ico,color,25).pixmap(25,25));tile.setAlignment(Qt.AlignmentFlag.AlignCenter);tile.setFixedSize(50,50);tile.setStyleSheet('background:rgba(144,70,194,80);border:0;border-radius:14px;');r.addWidget(tile)
            info=QVBoxLayout();info.setSpacing(4);info.addWidget(label(name,'metricLabel',True));value=label('—',role,True);info.addWidget(value);r.addLayout(info,1)
            spark=Sparkline(color) if chart else None
            if spark:r.addWidget(spark)
            stats.addWidget(card,1);return value,spark
        self.latency_value,self.latency_chart=metric(L('Processing latency'),'bolt','#f394ed',chart=True)
        self.backend_value,_=metric(L('Active engines'),'layers','#c4a0ff','metricSmall')
        self.drop_value,self.drop_chart=metric(L('Dropped segments'),'alert','#82e9af',chart=True)
        l.addLayout(stats)
        hist=GlassFrame('dialog');hh=QVBoxLayout(hist);hh.setContentsMargins(0,0,0,0);hh.setSpacing(0)
        header=QFrame();header.setObjectName('dialogHeader');r=QHBoxLayout(header);r.setContentsMargins(19,12,17,12);r.setSpacing(13)
        mark=QLabel();mark.setPixmap(icon('text','#d3b1ff',21).pixmap(21,21));r.addWidget(mark);r.addWidget(label(L('Диалог'),'sectionTitle'));r.addStretch()
        self.show_overlay=Toggle(L('Субтитры'));self.show_overlay.setToolTip(L('Показывать перевод поверх окон'));self.show_overlay.setChecked(self.settings.get('show_overlay',True));r.addWidget(self.show_overlay)
        copy=self.decorated(button('','quiet'),'copy');copy.setFixedSize(37,36);copy.setToolTip(L('Copy dialogue'));r.addWidget(copy)
        clear=self.decorated(button('','quiet'),'trash');clear.setFixedSize(37,36);clear.setToolTip(L('Очистить диалог'));r.addWidget(clear);hh.addWidget(header)
        inner=QWidget();il=QVBoxLayout(inner);il.setContentsMargins(15,10,12,10);self.history=Transcript(L('Translations will appear here as you listen.'));self.history.setMinimumHeight(80);copy.clicked.connect(self.history.copy_all);clear.clicked.connect(self.history.clear);il.addWidget(self.history,1);hh.addWidget(inner,1);l.addWidget(hist,1)
        self.meter=label('');self.meter.hide();self.tabs.addWidget(w)
    def sync_capture_device(self):
        if hasattr(self.device,'setting_row'):self.device.setting_row.setVisible(not self.application.currentData())
        self.device.setEnabled(self.voice_stop is None and not self.application.currentData())
    def build_text(self):
        w,l=page();header(l,'',L('Переписка'),L('Natural messages. Private, local translation.'));p,pl=panel();r=QHBoxLayout();r.setSpacing(22);left=QVBoxLayout();left.setSpacing(12);left.addWidget(label(L('Исходный текст'),'sectionTitle'));self.input=QPlainTextEdit();self.input.setPlaceholderText(L('Введи сообщение…'));left.addWidget(self.input,1);r.addLayout(left,1);right=QVBoxLayout();right.setSpacing(12);right.addWidget(label(L('Перевод'),'sectionTitle'));self.result=QPlainTextEdit();self.result.setReadOnly(True);self.result.setPlaceholderText('');right.addWidget(self.result,1);r.addLayout(right,1);pl.addLayout(r,1)
        r=QHBoxLayout();r.setSpacing(10);self.text_source=language_combo(self.settings.get('text_source','en' if EN else 'ru'),True);self.text_target=language_combo(self.settings.get('text_target','ru' if EN else 'en'));r.addWidget(self.text_source);r.addWidget(button('⇄','quiet',lambda:swap_languages(self.text_source,self.text_target)));r.addWidget(self.text_target);r.addWidget(button(L('Перевести'),'primary',self.translate_box));r.addStretch();self.copy_btn=self.decorated(button(L('Копировать'),fn=self.copy_translation),'copy');r.addWidget(self.copy_btn);pl.addLayout(r);l.addWidget(p,1);self.tabs.addWidget(w)
    def copy_translation(self):
        if self.result.toPlainText():QApplication.clipboard().setText(self.result.toPlainText());self.status.setText(L('Перевод скопирован.'))
    def build_settings(self):
        w,l=page();header(l,'',L('Настройки'),L('Personalize your Bridge experience.'));sc=QScrollArea();sc.setWidgetResizable(True);inner,il=page();sc.setWidget(inner);l.addWidget(sc,1)
        p,pl=panel();pl.addWidget(label(L('Локальные модели'),'sectionTitle'));self.speed=QComboBox();self.speed.addItem(L('Instant'),'fast');self.speed.addItem(L('Balanced'),'balanced');self.speed.addItem(L('Quality'),'quality');self.speed.setCurrentIndex(max(0,self.speed.findData(self.settings.get('speed','balanced'))));self.setting_rows(pl,[(L('Performance'),L('Fast and Balanced: OPUS-MT; Quality: Qwen 7B'),self.speed)]);self.gpu=Toggle(L('Ускорение Whisper через NVIDIA CUDA'));self.gpu.setChecked(self.settings.get('gpu_v6',True));self.threshold=ValueSlider(.001,.08,self.settings.get('threshold',.007),scale=1000);self.setting_rows(pl,[(L('Чувствительность'),L('Меньше = выше чувствительность'),self.threshold)]);pl.addWidget(self.gpu);self.gpu.setToolTip(L('NVIDIA runtime included; compatible driver required. CPU fallback is automatic.'));self.model_btn=button(L('Check local engine'),fn=self.prepare_model);pl.addWidget(self.model_btn);il.addWidget(p)
        p,pl=panel();pl.addWidget(label(L('Advanced audio'),'sectionTitle'));self.setting_rows(pl,[(L('Capture output'),L('Only used for whole-system capture. Default follows the current Windows output.'),self.device)]);pl.addWidget(label(L('Only used for whole-system capture. Default follows the current Windows output.'),'muted',True));il.addWidget(p)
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
        self.voice_btn.setIcon(icon('play' if not active else 'stop','#ffffff' if not active else '#441831',18))
        if active:self.latency_value.setText('—');self.backend_value.setText('—');self.drop_value.setText('—');self.latency_chart.reset();self.drop_chart.reset()
