import os,struct
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QBuffer,QIODevice,QRectF,Qt
from PySide6.QtGui import QImage,QPainter,QPainterPath,QColor,QLinearGradient,QPen
from PySide6.QtSvg import QSvgRenderer
root=Path(__file__).resolve().parent/'assets'
app=QApplication([])
svg=QSvgRenderer(str(root/'bridge-logo.svg'));assert svg.isValid()
frames=[]
for n in (16,20,24,32,40,48,64,96,128,256):
    img=QImage(n,n,QImage.Format.Format_ARGB32_Premultiplied);img.fill(Qt.GlobalColor.transparent)
    p=QPainter(img);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.scale(n/128,n/128)
    r=QRectF(2,2,124,124);path=QPainterPath();path.addRoundedRect(r,28,28)
    g=QLinearGradient(0,0,128,128);g.setColorAt(0,QColor('#38216b'));g.setColorAt(.55,QColor('#1e1845'));g.setColorAt(1,QColor('#37245e'))
    p.fillPath(path,g);p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor('#9c7af1'),1.8));p.drawPath(path)
    svg.render(p,QRectF(10,10,108,108));p.end()
    buf=QBuffer();buf.open(QIODevice.OpenModeFlag.WriteOnly);assert img.save(buf,'PNG');frames.append((n,bytes(buf.data())))
    if n==256:img.save(str(root/'bridge-app.png'))
offset=6+16*len(frames);out=bytearray(struct.pack('<HHH',0,1,len(frames)))
for n,data in frames:
    out+=struct.pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(data),offset);offset+=len(data)
for _,data in frames:out+=data
(root/'bridge.ico').write_bytes(out)
