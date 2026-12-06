from pathlib import Path
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QColor,QPainter,QPainterPath,QPixmap,QLinearGradient
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QSizePolicy

ART=Path(__file__).parent/'assets'/'scenes'

class ArtworkPanel(QWidget):
    def __init__(self,child=False,parent=None,asset=None):
        super().__init__(parent);self.child=child
        self.art=QPixmap(str(ART/(asset or ('forest-library-v1.png' if child else 'conversation-studio-v1.png'))))
        self.setMinimumWidth(100)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        path=QPainterPath();path.addRoundedRect(QRectF(self.rect()),24,24);p.setClipPath(path)
        p.fillRect(self.rect(),QColor('#F3F5E5' if self.child else '#FAF1E3'))
        if not self.art.isNull():
            target=QRectF(self.rect());ratio=max(target.width()/self.art.width(),target.height()/self.art.height())
            width=self.art.width()*ratio;height=self.art.height()*ratio
            p.drawPixmap(QRectF(self.width()-width,(self.height()-height)/2,width,height),self.art,QRectF(self.art.rect()))
        wash=QLinearGradient(0,0,self.width(),0)
        wash.setColorAt(0,QColor(255,250,239,248));wash.setColorAt(.45,QColor(255,250,239,220));wash.setColorAt(1,QColor(255,250,239,0))
        p.fillRect(self.rect(),wash);p.end()

class SceneBanner(ArtworkPanel):
    def __init__(self,title,detail='',child=False,height=126,tag='SPROUTSPEAK',parent=None):
        super().__init__(child,parent);self.setMinimumHeight(height);self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Minimum)
        box=QVBoxLayout(self);box.setContentsMargins(24,15,24,16);box.setSpacing(5)
        for value,size,color in [(title,27,'#314633' if child else '#24464E'),(detail,15,'#5E6D64')]:
            if not value:continue
            item=QLabel(value);item.setTextFormat(Qt.PlainText);item.setWordWrap(True)
            item.setMaximumWidth(650 if height<160 else 420)
            item.setStyleSheet(f'background:transparent;color:{color};font-size:{size}px;font-weight:{700 if size!=15 else 400};border:0;')
            box.addWidget(item)
