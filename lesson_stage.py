from pathlib import Path
from PySide6.QtCore import QRectF,Qt
from PySide6.QtGui import QPainter,QPainterPath,QPixmap
from PySide6.QtWidgets import QWidget,QHBoxLayout


class LessonStage(QWidget):
    """Readable native exercise controls over the illustrated practice stage."""
    def __init__(self,parent=None):
        super().__init__(parent);self.setMinimumHeight(230)
        self.art=QPixmap(str(Path(__file__).parent/'assets'/'scenes'/'forest-stage-v1.png'))
        self.row=QHBoxLayout(self);self.row.setContentsMargins(40,20,40,20);self.row.setSpacing(20)
        self.setAccessibleName('Ормандағы сөз жаттығуының сахнасы')
    def paintEvent(self,event):
        if self.art.isNull():return
        p=QPainter(self);p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        clip=QPainterPath();clip.addRoundedRect(QRectF(self.rect()),26,26);p.setClipPath(clip)
        p.drawPixmap(QRectF(self.rect()),self.art,QRectF(self.art.rect()));p.end()
