"""Native, scalable visuals for the speech companion."""
import math
from pathlib import Path
from PySide6.QtCore import Qt,QRectF,QPointF,QTimer,QSize
from PySide6.QtGui import QColor,QPainter,QPainterPath,QPen,QPixmap,QIcon
from PySide6.QtWidgets import QWidget,QFrame,QHBoxLayout,QVBoxLayout,QLabel


class CompanionMark(QWidget):
    def __init__(self,child=False,reduced=False,compact=False,parent=None):
        super().__init__(parent);self.child=child;self.phase=0
        self.setFixedSize(54 if compact else 100,54 if compact else 100)
        self.timer=QTimer(self);self.timer.setInterval(70);self.timer.timeout.connect(self.tick)
        self.reduced=reduced;self.setAccessibleName('SproutSpeak көмекшісі')
    def showEvent(self,event):
        if not self.reduced:self.timer.start()
        super().showEvent(event)
    def hideEvent(self,event):
        self.timer.stop();super().hideEvent(event)
    def tick(self):self.phase+=.09;self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.scale(self.width()/100,self.height()/100)
        p.translate(0,math.sin(self.phase)*1.5 if not self.reduced else 0)
        p.setPen(Qt.NoPen);p.setBrush(QColor('#E1D6F4') if self.child else QColor(255,255,255,24));p.drawEllipse(QRectF(2,7,96,88))
        p.setBrush(QColor('#FFF9E8'));p.drawRoundedRect(QRectF(15,28,70,54),22,22)
        path=QPainterPath();path.moveTo(31,73);path.lineTo(28,91);path.lineTo(48,78);path.closeSubpath();p.drawPath(path)
        p.setPen(QPen(QColor('#83A65B'),3,Qt.SolidLine,Qt.RoundCap));p.drawLine(QPointF(49,29),QPointF(49,12))
        p.setPen(Qt.NoPen);p.setBrush(QColor('#9EBC65'))
        leaf=QPainterPath();leaf.moveTo(49,22);leaf.cubicTo(34,23,30,7,33,6);leaf.cubicTo(46,6,51,13,49,22);p.drawPath(leaf)
        leaf=QPainterPath();leaf.moveTo(49,17);leaf.cubicTo(49,4,62,1,67,4);leaf.cubicTo(65,15,56,20,49,17);p.drawPath(leaf)
        ink=QColor('#7150A1' if self.child else '#2C6263')
        if self.child:
            p.setBrush(ink);p.drawEllipse(QRectF(34,47,6,9));p.drawEllipse(QRectF(60,47,6,9))
            p.setPen(QPen(ink,2.5,Qt.SolidLine,Qt.RoundCap));p.setBrush(Qt.NoBrush);p.drawArc(QRectF(43,52,15,13),190*16,160*16)
            p.setPen(Qt.NoPen);p.setBrush(QColor('#EDBBAA'));p.drawEllipse(QRectF(25,59,12,6));p.drawEllipse(QRectF(65,59,12,6))
        else:
            p.setPen(QPen(ink,4,Qt.SolidLine,Qt.RoundCap))
            for i,height in enumerate([10,21,30,17,8]):
                p.drawLine(QPointF(34+i*8,55-height/2),QPointF(34+i*8,55+height/2))
        p.end()


class AssistantHeader(QFrame):
    def __init__(self,child=False,reduced=False,compact=False,parent=None):
        super().__init__(parent);self.setObjectName('companionHeader')
        self.setStyleSheet('QFrame#companionHeader{border:0;border-radius:24px;background:'+
            ('qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #EEE4FA,stop:1 #E7EFCF)' if child else 'qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #214F55,stop:1 #397477)')+';}')
        box=QHBoxLayout(self);box.setContentsMargins(16,9 if compact else 14,22,9 if compact else 14);box.setSpacing(15)
        box.addWidget(CompanionMark(child,reduced,compact,self));copy=QVBoxLayout();copy.setSpacing(4);box.addLayout(copy,1)
        items=[]
        items+=[('Бірге табамыз!' if child else 'Сөйлеу көмекшісі',25 if compact else 28)]
        for text,size in items:
            item=QLabel(text);item.setWordWrap(True);item.setTextFormat(Qt.PlainText)
            item.setStyleSheet(f'background:transparent;border:0;color:{"#523D6C" if child else "#FFF7E7"};font-size:{size}px;font-weight:{700 if size!=15 else 400};')
            copy.addWidget(item)


def help_icon(symbol,child=False):
    from child_ui import action_icon
    source=action_icon(symbol).pixmap(QSize(32,32))
    ink=QPixmap(source.size());ink.fill(Qt.transparent);p=QPainter(ink);p.drawPixmap(0,0,source)
    p.setCompositionMode(QPainter.CompositionMode_SourceIn);p.fillRect(ink.rect(),QColor('#7751B6' if child else '#326367'));p.end()
    tile=QPixmap(54,54);tile.fill(Qt.transparent);p=QPainter(tile);p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen);p.setBrush(QColor('#EEE5FA' if child else '#E7F0E8'));p.drawRoundedRect(QRectF(1,1,52,52),16,16);p.drawPixmap(11,11,ink);p.end()
    return QIcon(tile)


class ListeningCorner(QFrame):
    def __init__(self,parent=None):
        super().__init__(parent);self.setFixedWidth(210);self.setObjectName('listeningCorner')
        self.setStyleSheet('QFrame#listeningCorner{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #E9F0D5,stop:1 #F4EDD9);border:1px solid #E1E6CF;border-radius:24px;}')
        box=QVBoxLayout(self);box.setContentsMargins(8,6,8,12);box.setSpacing(1)
        picture=QLabel();picture.setStyleSheet('background:transparent;border:0;');picture.setAlignment(Qt.AlignCenter)
        art=QPixmap(str(Path(__file__).parent/'assets'/'scenes'/'rabbit-helper-v1.png'))
        if not art.isNull():picture.setPixmap(art.scaled(170,158,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        picture.setMinimumHeight(158)
        box.addWidget(picture,1)
        caption=QLabel('Бірге үйренейік!');caption.setAlignment(Qt.AlignCenter);caption.setStyleSheet('font-size:16px;font-weight:700;color:#5C7250;background:transparent;border:0;');box.addWidget(caption)
