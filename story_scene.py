from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QPixmap,QPainter,QPainterPath,QColor,QLinearGradient
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel
from visual_components import ART

class StoryMoment(QWidget):
    def __init__(self,icon,cue,step,total,parent=None):
        super().__init__(parent)
        self.setObjectName('storyMoment');self.setFixedHeight(280)
        self.art=QPixmap(str(ART/'city-conversation.png'))
        box=QVBoxLayout(self);box.setContentsMargins(22,20,22,22)
        top=QHBoxLayout();badge=QLabel(icon);badge.setStyleSheet('background:#FFF6E8;color:#254D53;border-radius:16px;padding:8px;font-size:25px;')
        top.addWidget(badge);top.addStretch()
        count=QLabel(f'{step+1} / {total}');count.setAccessibleName(f'{total} қадамның {step+1}-қадамы')
        count.setStyleSheet('background:#244C55;color:white;border-radius:14px;padding:7px 12px;font-size:17px;')
        top.addWidget(count);box.addLayout(top);box.addStretch()
        cue_label=QLabel(cue);cue_label.setWordWrap(True);cue_label.setTextFormat(Qt.PlainText)
        cue_label.setStyleSheet('background:transparent;color:#FFFFFF;font-size:29px;font-weight:650;border:0;')
        box.addWidget(cue_label)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        shape=QPainterPath();shape.addRoundedRect(QRectF(self.rect()),24,24);painter.setClipPath(shape)
        painter.fillRect(self.rect(),QColor('#244C55'))
        if not self.art.isNull():
            ratio=max(self.width()/self.art.width(),self.height()/self.art.height())
            w,h=self.art.width()*ratio,self.art.height()*ratio
            painter.drawPixmap(QRectF((self.width()-w)/2,(self.height()-h)/2,w,h),self.art,QRectF(self.art.rect()))
        fade=QLinearGradient(0,50,0,self.height());fade.setColorAt(0,QColor(15,40,45,0));fade.setColorAt(1,QColor(15,40,45,240))
        painter.fillRect(self.rect(),fade);painter.end()
