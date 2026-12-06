"""Native components shared by every SproutSpeak screen family."""
import math
from PySide6.QtCore import Qt, QRectF, QPointF, QSize, QTimer, QEasingCurve, QPropertyAnimation
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QIcon, QPixmap
from PySide6.QtWidgets import (QWidget,QFrame,QLabel,QVBoxLayout,QHBoxLayout,QGridLayout,
    QPushButton,QDialog,QGraphicsOpacityEffect,QScrollArea,QSizePolicy)


def text(value, name='', center=False):
    item=QLabel(str(value)); item.setTextFormat(Qt.PlainText); item.setWordWrap(True); item.setObjectName(name)
    if center:item.setAlignment(Qt.AlignCenter)
    return item


def card(title='', detail='', tone='surface'):
    item=QFrame(); item.setObjectName(tone)
    box=QVBoxLayout(item); box.setContentsMargins(22,18,22,18); box.setSpacing(12)
    if title:box.addWidget(text(title,'sectionTitle'))
    if detail:box.addWidget(text(detail,'muted'))
    return item,box


def heading(title, detail='', eyebrow=''):
    item=QWidget(); box=QVBoxLayout(item);box.setContentsMargins(0,0,0,0);box.setSpacing(6)
    if eyebrow:box.addWidget(text(eyebrow,'eyebrow'))
    box.addWidget(text(title,'title'))
    if detail:box.addWidget(text(detail,'muted'))
    return item


class Emblem(QWidget):
    def __init__(self,kind='sprout',child=False,size=100,parent=None):
        super().__init__(parent);self.kind=kind;self.child=child;self.setFixedSize(size,size)
        self.setAccessibleName({'sprout':'Өскін','book':'Кітап','mail':'Хат','mic':'Микрофон','star':'Жетістік','person':'Профиль','chart':'Прогресс'}.get(kind,kind))

    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.scale(self.width()/100,self.height()/100)
        ink=QColor('#7952B4' if self.child else '#355F72')
        p.setPen(Qt.NoPen);p.setBrush(QColor('#F0E8FA' if self.child else '#E4EEF0'));p.drawRoundedRect(QRectF(2,2,96,96),30,30)
        p.setPen(QPen(ink,4,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.setBrush(Qt.NoBrush)
        if self.kind=='book':
            for x in (20,50):p.drawRoundedRect(QRectF(x,27,30,48),5,5)
            p.drawLine(50,27,50,80)
        elif self.kind=='mail':
            p.drawRoundedRect(QRectF(18,30,64,44),8,8);p.drawLine(20,33,50,55);p.drawLine(50,55,80,33)
        elif self.kind=='mic':
            p.drawRoundedRect(QRectF(38,18,24,44),12,12);p.drawArc(QRectF(27,35,46,40),180*16,180*16);p.drawLine(50,75,50,85);p.drawLine(38,85,62,85)
        elif self.kind=='person':
            p.drawEllipse(QRectF(35,20,30,30));p.drawArc(QRectF(22,52,56,50),0,180*16)
        elif self.kind=='chart':
            p.setBrush(ink);p.setPen(Qt.NoPen)
            for x,h in ((25,24),(44,45),(63,60)):p.drawRoundedRect(QRectF(x,80-h,12,h),5,5)
        elif self.kind=='star':
            path=QPainterPath()
            for i in range(10):
                r=32 if i%2==0 else 15;point=QPointF(50+math.cos(i*math.pi/5-math.pi/2)*r,50+math.sin(i*math.pi/5-math.pi/2)*r)
                path.moveTo(point) if i==0 else path.lineTo(point)
            path.closeSubpath();p.setBrush(QColor('#FFD39D'));p.drawPath(path)
        else:
            p.drawLine(50,78,50,44);p.setBrush(QColor('#94BB5B'));p.setPen(Qt.NoPen)
            leaf=QPainterPath(QPointF(50,54));leaf.cubicTo(14,57,19,27,23,28);leaf.cubicTo(49,27,53,43,50,54)
            leaf.moveTo(50,44);leaf.cubicTo(47,18,76,18,80,23);leaf.cubicTo(79,47,62,50,50,44);p.drawPath(leaf)
        p.end()


def identity(name,subtitle='',child=False):
    item,box=card(tone='tintCard');row=QHBoxLayout();row.setSpacing(18);row.addWidget(Emblem('person',child,80))
    info=QVBoxLayout();info.addWidget(text(name,'sectionTitle'));info.addWidget(text(subtitle,'muted'));row.addLayout(info,1);box.addLayout(row)
    return item


def empty_state(title,detail,kind='sprout',action=None,caption='Бастау',child=False):
    item,box=card(tone='emptyCard');box.addWidget(Emblem(kind,child,110),0,Qt.AlignHCenter)
    box.addWidget(text(title,'sectionTitle',True));box.addWidget(text(detail,'muted',True))
    if action:
        b=QPushButton(caption);b.setObjectName('primary');b.clicked.connect(action);box.addWidget(b,0,Qt.AlignHCenter)
    return item


def dialog_header(dialog,title,detail='',kind='sprout'):
    dialog.setObjectName('designedDialog');dialog.setMinimumWidth(460)
    root=dialog.layout()
    if root is None:root=QVBoxLayout(dialog)
    root.setContentsMargins(26,24,26,24);root.setSpacing(16)
    row=QHBoxLayout();row.addWidget(Emblem(kind,size=64));row.addWidget(heading(title,detail),1)
    root.insertLayout(0,row)
    return root


def ask(parent,title,detail,accept='Растау',kind='sprout'):
    dialog=QDialog(parent);dialog.setWindowTitle(title);root=dialog_header(dialog,title,detail,kind)
    actions=QHBoxLayout();cancel=QPushButton('Бас тарту');yes=QPushButton(accept);yes.setObjectName('primary')
    cancel.clicked.connect(dialog.reject);yes.clicked.connect(dialog.accept);actions.addWidget(cancel);actions.addWidget(yes);root.addLayout(actions)
    cancel.setDefault(True);cancel.setFocus()
    return dialog.exec()==QDialog.Accepted


def password_prompt(parent,title,detail):
    from PySide6.QtWidgets import QLineEdit
    dialog=QDialog(parent);dialog.setWindowTitle(title);root=dialog_header(dialog,title,detail,'person')
    field=QLineEdit();field.setEchoMode(QLineEdit.Password);field.setAccessibleName('Ересек аккаунтының құпиясөзі');root.addWidget(field)
    row=QHBoxLayout();cancel=QPushButton('Бас тарту');go=QPushButton('Растау');go.setObjectName('primary')
    cancel.clicked.connect(dialog.reject);go.clicked.connect(dialog.accept);field.returnPressed.connect(dialog.accept)
    row.addWidget(cancel);row.addWidget(go);root.addLayout(row);field.setFocus()
    accepted=dialog.exec()==QDialog.Accepted
    return field.text() if accepted else '',accepted


class StepDots(QWidget):
    def __init__(self,total,current,child=False,parent=None):
        super().__init__(parent);self.total=max(1,total);self.current=max(0,current);self.child=child
        self.setFixedHeight(36);self.setAccessibleName('%s / %s қадам' % (current,total))

    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setPen(Qt.NoPen)
        gap=32;start=(self.width()-(self.total-1)*gap)/2
        for i in range(self.total):
            p.setBrush(QColor(('#7952B4' if self.child else '#355F72') if i<self.current else '#E4DEEE'))
            p.drawEllipse(QPointF(start+i*gap,18),9,9)
        p.end()


def animate_in(widget,reduced=False):
    if reduced:return
    effect=QGraphicsOpacityEffect(widget);widget.setGraphicsEffect(effect)
    motion=QPropertyAnimation(effect,b'opacity',widget);motion.setDuration(180);motion.setStartValue(.2);motion.setEndValue(1)
    motion.setEasingCurve(QEasingCurve.OutCubic);motion.finished.connect(lambda:widget.setGraphicsEffect(None))
    widget._appearance=motion;motion.start()


def decorate_panel(widget,title,detail='',kind='sprout'):
    root=widget.layout()
    if root is None:return
    items=[]
    while root.count():items.append(root.takeAt(0))
    root.setContentsMargins(4,12,4,12);root.setSpacing(18)
    surface,body=card()
    from visual_components import SceneBanner
    body.addWidget(SceneBanner(title,detail,False,115,'ЖЕКЕ КЕҢІСТІК'))
    for item in items:
        if item.widget():body.addWidget(item.widget())
        elif item.layout():body.addLayout(item.layout())
        else:body.addItem(item)
    root.addWidget(surface)


class CardGrid(QWidget):
    def __init__(self,columns=2,parent=None):
        super().__init__(parent);self.maximum_columns=columns;self.columns=columns;self.items=[]
        self.grid=QGridLayout(self);self.grid.setContentsMargins(0,0,0,0);self.grid.setSpacing(18)
        for index in range(columns):self.grid.setColumnStretch(index,1)

    def add(self,item):
        i=len(self.items);self.items.append(item);self.grid.addWidget(item,i//self.columns,i%self.columns)

    def resizeEvent(self,event):
        columns=max(1,min(self.maximum_columns,self.width()//340))
        if columns!=self.columns:
            self.columns=columns
            for index in range(self.maximum_columns):self.grid.setColumnStretch(index,1 if index<columns else 0)
            for i,item in enumerate(self.items):self.grid.removeWidget(item);self.grid.addWidget(item,i//columns,i%columns)
        super().resizeEvent(event)
