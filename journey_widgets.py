"""Shared, native controls over local illustration assets."""
import math
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QPointF, QTimer, Signal, QVariantAnimation, QEasingCurve
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QBoxLayout, QPushButton, QSizePolicy, QGridLayout, QLabel

ASSETS = Path(__file__).with_name('assets') / 'scenes'


class SceneArt(QWidget):
    def __init__(self, kind='adult', reduced=True, parent=None):
        super().__init__(parent)
        self.kind, self.reduced, self.phase = kind, reduced, 0
        self.image = QPixmap(str(ASSETS / ('forest-world-v1.png' if kind == 'child' else 'city-conversation.png')))
        self.setMinimumSize(240, 190)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAccessibleName('Қоянның саяхат әлемі' if kind == 'child' else 'Қаладағы әңгіме көрінісі')
        self.timer = QTimer(self)
        self.timer.setInterval(50)
        self.timer.timeout.connect(self.tick)

    def tick(self):
        self.phase += .035
        self.update()

    def set_reduced(self, reduced):
        self.reduced = reduced
        if reduced:
            self.timer.stop()
        elif self.isVisible():
            self.timer.start()
        self.update()

    def showEvent(self, event):
        if not self.reduced:
            self.timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 28, 28)
        p.setClipPath(clip)
        p.fillRect(self.rect(), QColor('#EEE7DA'))
        if not self.image.isNull():
            scale = max(self.width()/self.image.width(), self.height()/self.image.height())
            w, h = self.image.width()*scale, self.image.height()*scale
            p.drawPixmap(QRectF((self.width()-w)/2, (self.height()-h)*.55, w, h), self.image, QRectF(self.image.rect()))
        # A small ambient gleam is independent of the artwork; no moving UI targets.
        if not self.reduced:
            p.setPen(Qt.NoPen)
            for i in range(3):
                alpha = int(30 + 25*(1+math.sin(self.phase+i*1.7)))
                p.setBrush(QColor(255, 251, 226, alpha))
                p.drawEllipse(QPointF(self.width()*(.65+i*.1), self.height()*.22+math.sin(self.phase+i)*8), 3, 3)
        p.end()


class AdaptivePair(QWidget):
    """Side-by-side at desktop width, stacked in compact windows."""
    def __init__(self, left, right, ratio=(6, 5), breakpoint=760, parent=None, compact_first='right'):
        super().__init__(parent)
        self.breakpoint = breakpoint
        self.compact_first=compact_first
        self.left = left
        self.full_height = left.minimumHeight()
        self.box = QBoxLayout(QBoxLayout.LeftToRight, self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.setSpacing(24)
        self.box.addWidget(left, ratio[0])
        self.box.addWidget(right, ratio[1])

    def resizeEvent(self, event):
        compact = self.width() < self.breakpoint
        self.left.setMinimumHeight(190 if compact else self.full_height)
        self.box.setDirection((QBoxLayout.BottomToTop if self.compact_first=='right' else QBoxLayout.TopToBottom) if compact else QBoxLayout.LeftToRight)
        super().resizeEvent(event)


class RouteStrip(QWidget):
    selected = Signal(int)

    def __init__(self, titles, completed, current=0, child=False, parent=None, reduced=True):
        super().__init__(parent)
        self.current, self.child = current, child
        self.reduced = reduced
        self.halo = 0
        self.motion = QVariantAnimation(self)
        self.motion.setDuration(380)
        self.motion.setStartValue(0.0)
        self.motion.setEndValue(1.0)
        self.motion.setEasingCurve(QEasingCurve.OutCubic)
        self.motion.valueChanged.connect(self.animate)
        self.buttons = []
        self.cells = []
        self.columns = len(titles)
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(4, 10, 4, 4)
        self.grid.setSpacing(8)
        captions = ['Үй','Орман','Жеміс','Аспан','Мектеп','Саяхат'] if child else ['Кафе','Дүкен','Бағыт','Танысу','Жұмыс','Қоңырау','Сапар','Қонақ','Саябақ','Кітапхана']
        for i, title in enumerate(titles):
            cell = QWidget()
            box = QVBoxLayout(cell)
            box.setContentsMargins(0, 0, 0, 0)
            b = QPushButton(('✓' if completed[i] else str(i+1)))
            b.setObjectName('routeStop')
            b.setCheckable(True)
            b.setChecked(i == current)
            b.setFixedSize(56, 56)
            b.setCursor(Qt.PointingHandCursor)
            b.setAccessibleName('%s. %s%s' % (i+1, title, '. Орындалды' if completed[i] else ''))
            b.setToolTip(title)
            b.clicked.connect(lambda checked=False, index=i: self.choose(index))
            box.addWidget(b, 0, Qt.AlignHCenter)
            caption = QLabel(captions[i] if i < len(captions) else title)
            caption.setAlignment(Qt.AlignCenter)
            caption.setStyleSheet('background:transparent; color:#606078; font-size:18px;')
            box.addWidget(caption)
            self.buttons.append(b)
            self.cells.append(cell)
            self.grid.addWidget(cell, 0, i)
        color = '#7850B7' if child else '#455CE9'
        self.setStyleSheet('QPushButton#routeStop {background:white; color:%s; border:3px solid #DED9EC; border-radius:28px; font-size:24px; padding:0; min-height:50px; max-height:50px; min-width:50px; max-width:50px;} '
                          'QPushButton#routeStop:checked {background:%s; color:white; border-color:%s;} '
                          'QPushButton#routeStop:hover, QPushButton#routeStop:focus {border-color:%s;}' % (color,color,color,color))

    def choose(self, index):
        self.current = index
        for i, b in enumerate(self.buttons):
            b.setChecked(i == index)
        self.selected.emit(index)
        if not self.reduced:
            self.motion.stop()
            self.motion.start()
        self.update()

    def animate(self, value):
        self.halo = math.sin(float(value)*math.pi)
        self.update()

    def resizeEvent(self, event):
        columns = len(self.cells) if self.width() >= (1020 if len(self.cells)>6 else 620) else (5 if len(self.cells)>6 else 3)
        if columns != self.columns:
            self.columns = columns
            for i, cell in enumerate(self.cells):
                self.grid.removeWidget(cell)
                self.grid.addWidget(cell,i//columns,i%columns)
        super().resizeEvent(event)

    def set_reduced(self, reduced):
        self.reduced = reduced
        if reduced:
            self.motion.stop()
            self.halo = 0
            self.update()

    def hideEvent(self, event):
        self.motion.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor('#DDD6E8' if self.child else '#D5DAF7'), 5, Qt.DashLine, Qt.RoundCap))
        for start in range(0,len(self.buttons),self.columns):
            row=self.buttons[start:start+self.columns]
            first=row[0].mapTo(self,row[0].rect().center())
            last=row[-1].mapTo(self,row[-1].rect().center())
            p.drawLine(first,last)
        if self.halo:
            target=self.buttons[self.current]
            center=target.mapTo(self,target.rect().center())
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor('#AB8AD5' if self.child else '#8C9BF8'),2))
            radius=31+7*self.halo
            p.drawEllipse(QPointF(center),radius,radius)
        p.end()
