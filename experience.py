"""Original, resolution-independent places and interactive learning worlds."""
import math
from PySide6.QtCore import Qt,QRectF,QPointF,QSize,Signal,QTimer,QElapsedTimer
from PySide6.QtGui import QPainter,QPainterPath,QColor,QPen,QFont,QLinearGradient,QPolygonF
from PySide6.QtWidgets import QWidget,QAbstractButton,QFrame,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QSizePolicy
from meadow import rabbit,star

CHILD_NAMES=['Үй','Орман','Жеміс бағы','Аспан','Мектеп','Саяхат']
ADULT_NAMES=['Кафе','Дүкен','Бағыт','Танысу','Жұмыс','Қоңырау','Сапар','Қонақ','Саябақ','Кітапхана']
COLORS=['#D7E7C6','#E2EBD7','#F4DFC4','#DAE7EE','#E3DBEE','#E0E9D0']


def rounded(p,x,y,w,h,color,r=10):
    p.setPen(Qt.NoPen);p.setBrush(QColor(color));p.drawRoundedRect(QRectF(x,y,w,h),r,r)


from scene_art import landmark as place, landscape, cloud


class PlaceButton(QAbstractButton):
    def __init__(self,index,title,child,done=False,parent=None):
        super().__init__(parent);self.index=index;self.child=child;self.done=done
        self.setText(title);self.setCheckable(True);self.setCursor(Qt.PointingHandCursor);self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName(title+(' · Орындалды' if done else ' · Таңдау'));self.setToolTip(title)
        self.setMinimumSize(96,112);self.setAttribute(Qt.WA_Hover)

    def sizeHint(self):return QSize(140,142)

    def enterEvent(self,event):self.update();super().enterEvent(event)
    def leaveEvent(self,event):self.update();super().leaveEvent(event)

    def keyPressEvent(self,event):
        if event.key() in (Qt.Key_Return,Qt.Key_Enter):self.click()
        else:super().keyPressEvent(event)

    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        w,h=self.width(),self.height();side=min(112,w-16,h-33);x=(w-side)/2
        active=self.isChecked();hover=self.underMouse() or self.hasFocus();dy=3 if self.isDown() else -2 if hover else 0
        radius=side*.34 if self.child else 20
        rounded(p,x,10,side,side,'#AEC29F' if self.child else '#173E50',radius)
        gradient=QLinearGradient(x,4,x+side,side)
        tones=('#FCF8E7','#F0E9D5') if self.child else ('#F9F5E9','#DFE8E1')
        gradient.setColorAt(0,QColor(tones[0]));gradient.setColorAt(1,QColor(tones[1]))
        p.setBrush(gradient);p.setPen(Qt.NoPen);p.drawRoundedRect(QRectF(x,4+dy,side,side),radius,radius)
        if active or hover:
            p.setBrush(Qt.NoBrush);p.setPen(QPen(QColor('#7956B1' if self.child else '#F2CB91'),3 if active else 2));p.drawRoundedRect(QRectF(x,4+dy,side,side),radius,radius)
        p.save();p.translate(x+side*.06,side*.12+dy+3);p.scale(side*.88/100,side*.88/100);place(p,self.index,self.child);p.restore()
        # Numbered stops stay readable; completion is based on saved progress.
        p.setPen(Qt.NoPen);p.setBrush(QColor('#527660' if self.done else '#7956B1' if active and self.child else '#355F72' if active else '#FFFFFF'))
        p.drawEllipse(QPointF(x+side-3,14+dy),12,12)
        p.setPen(QColor('white' if active or self.done else '#506760'));font=QFont('Segoe UI');font.setPixelSize(12);font.setBold(True);p.setFont(font)
        p.drawText(QRectF(x+side-15,2+dy,24,24),Qt.AlignCenter,'✓' if self.done else str(self.index+1))
        font.setPixelSize(16 if w<120 else 18);font.setBold(active);p.setFont(font)
        if active:
            p.setPen(Qt.NoPen);p.setBrush(QColor('#7956B1' if self.child else '#F2D3A0'));p.drawRoundedRect(QRectF(3,side+13,w-6,27),13,13)
        ink=('#FFFFFF' if active else '#344737') if self.child else ('#22495B' if active else '#F5F3E9')
        p.setPen(QColor(ink));p.drawText(QRectF(0,side+13,w,27),Qt.AlignCenter,self.text());p.end()


class WorldMap(QWidget):
    selected=Signal(int)
    def __init__(self,titles,completed,current=0,child=True,reduced=False,parent=None):
        super().__init__(parent);self.child=child;self.current=current;self.reduced=reduced;self.phase=0;self.columns=3 if child else 5
        self.setMinimumHeight(310 if child else 300);self.setMinimumWidth(480);self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        names=CHILD_NAMES if child else ADULT_NAMES
        self.buttons=[]
        for i,title in enumerate(titles):
            b=PlaceButton(i,names[i],child,completed[i],self);b.setToolTip(title);b.setAccessibleName(title+(' · Орындалды' if completed[i] else ' · Таңдау'))
            b.setChecked(i==current);b.clicked.connect(lambda checked=False,n=i:self.choose(n));self.buttons.append(b)
        self.timer=QTimer(self);self.timer.setInterval(50);self.timer.timeout.connect(self.tick)
        self.travel=QElapsedTimer();self.departure=current
        self.setAccessibleName('Сөздер әлемінің интерактивті картасы' if child else 'Қала оқиғаларының картасы')

    def choose(self,index):
        if index!=self.current:
            self.departure=self.current
            if not self.reduced:self.travel.start()
        self.current=index
        for i,b in enumerate(self.buttons):b.setChecked(i==index)
        self.selected.emit(index);self.update()

    def tick(self):self.phase+=.04;self.update()
    def set_reduced(self,reduced):
        self.reduced=reduced
        if reduced:self.timer.stop();self.travel.invalidate()
        elif self.isVisible():self.timer.start()
        self.update()
    def showEvent(self,event):
        if not self.reduced:self.timer.start()
        super().showEvent(event)
    def hideEvent(self,event):self.timer.stop();self.travel.invalidate();super().hideEvent(event)

    def resizeEvent(self,event):
        w,h=self.width(),self.height();bw=min(154,int(w/self.columns)-14);bh=min(152,int(h*.43))
        if self.child:
            points=[(.17,.69),(.32,.27),(.49,.67),(.64,.25),(.81,.67),(.88,.22)] if w>=950 else [(.18,.28),(.50,.28),(.82,.28),(.82,.73),(.50,.73),(.18,.73)]
        else:points=[((i+.5)/5,.27 if row==0 else .74) for row in range(2) for i in (range(5) if row==0 else range(4,-1,-1))]
        self.centers=[QPointF(x*w,y*h) for x,y in points]
        for b,c in zip(self.buttons,self.centers):b.setGeometry(int(c.x()-bw/2),int(c.y()-bh/2),bw,bh)
        super().resizeEvent(event)

    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);w,h=self.width(),self.height()
        clip=QPainterPath();clip.addRoundedRect(QRectF(self.rect()),28,28);p.setClipPath(clip)
        landscape(p,w,h,self.child,0 if self.reduced else self.phase)
        if hasattr(self,'centers'):
            p.setBrush(Qt.NoBrush)
            road=QPainterPath(self.centers[0])
            for a,b in zip(self.centers,self.centers[1:]):road.cubicTo(QPointF((a.x()+b.x())/2,a.y()),QPointF((a.x()+b.x())/2,b.y()),b)
            p.setPen(QPen(QColor('#D7D1B8' if self.child else '#BBCBD0'),32 if self.child else 25,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.drawPath(road)
            p.setPen(QPen(QColor('#FFF9E6' if self.child else '#F9FAF6'),25 if self.child else 19,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.drawPath(road)
        if not self.child and hasattr(self,'centers'):
            p.setPen(QPen(QColor('#A6BDBB'),1.5,Qt.DashLine));p.drawPath(road)
        if self.travel.isValid() and not self.reduced and hasattr(self,'centers'):
            t=min(1,self.travel.elapsed()/700)
            direction=1 if self.current>self.departure else -1
            stops=[self.centers[i] for i in range(self.departure,self.current+direction,direction)]
            route=QPainterPath(stops[0])
            for a,b in zip(stops,stops[1:]):route.cubicTo(QPointF((a.x()+b.x())/2,a.y()),QPointF((a.x()+b.x())/2,b.y()),b)
            point=route.pointAtPercent(t*t*(3-2*t))
            p.setPen(QPen(QColor('#FFF9E6'),3));p.setBrush(QColor('#7956B1' if self.child else '#D4A05E'));p.drawEllipse(point,7,7)
            if t>=1:self.travel.invalidate()
        if self.child and w>=950:
            p.save();p.translate(w*.065,h*.42+(0 if self.reduced else math.sin(self.phase)*3));p.scale(.40,.40);rabbit(p,0 if self.reduced else self.phase);p.restore()
        p.end()


class ScenePoster(QWidget):
    def __init__(self,index=0,child=False,parent=None):
        super().__init__(parent);self.index=index;self.child=child;self.setMinimumHeight(160)
        self.setAccessibleName((CHILD_NAMES if child else ADULT_NAMES)[index])
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);w,h=self.width(),self.height()
        clip=QPainterPath();clip.addRoundedRect(QRectF(self.rect()),24,24);p.setClipPath(clip)
        gradient=QLinearGradient(0,0,w,h);gradient.setColorAt(0,QColor('#E1ECDF' if self.child else '#E0EBE9'));gradient.setColorAt(1,QColor('#FAEDD6'))
        p.fillRect(self.rect(),gradient)
        p.setPen(Qt.NoPen);p.setBrush(QColor('#F9E3B1'));p.drawEllipse(QRectF(w*.72,h*.10,h*.22,h*.22))
        cloud(p,w*.19,h*.18,.65);cloud(p,w*.67,h*.13,.45)
        p.setBrush(QColor('#C9DBBB'));p.drawEllipse(QRectF(-w*.2,h*.67,w*1.4,h*.65))
        if not self.child:
            for x,height in [(.06,.31),(.20,.42),(.72,.36),(.86,.48)]:
                rounded(p,w*x,h*(.75-height),w*.10,h*height,'#BED0CF',6)
                for dx in (.02,.06):
                    for dy in (.05,.13,.21):rounded(p,w*(x+dx),h*(.75-height+dy),w*.02,h*.035,'#EDF1DE',1)
            rounded(p,0,h*.80,w,h*.20,'#C4D4CB',0)
            p.setPen(QPen(QColor('#F9F5E9'),3,Qt.DashLine));p.drawLine(QPointF(0,h*.91),QPointF(w,h*.91))
        scale=min(w/165,h/130);p.save();p.translate(w/2-50*scale,h*.5-37*scale);p.scale(scale,scale);place(p,self.index,self.child);p.restore()
        if not self.child:
            p.save();p.translate(w*.81,h*.79);p.scale(.4,.4);place(p,3,False);p.restore()
        p.end()


class JourneyBoard(QWidget):
    activated=Signal(int)
    def __init__(self,items,progress=None,current=0,child=True,preview=False,reduced=False,parent=None):
        super().__init__(parent);self.items=items;self.current=current;self.child=child;self.preview=preview
        progress=progress or {};self.progress=progress
        root=QVBoxLayout(self);root.setContentsMargins(0,0,0,0);root.setSpacing(10)
        self.map=WorldMap([i[1] for i in items],[progress.get(i[0],0)>=(3 if child else len(i[4])) for i in items],current,child,reduced)
        root.addWidget(self.map,1)
        dock=QFrame();dock.setObjectName('missionDock');row=QHBoxLayout(dock);row.setContentsMargins(20,14,20,14);row.setSpacing(18)
        self.index_label=QLabel();self.index_label.setObjectName('missionNumber');row.addWidget(self.index_label)
        info=QVBoxLayout();info.setSpacing(3);self.title=QLabel();self.title.setObjectName('missionTitle');self.title.setWordWrap(True)
        self.goal=QLabel();self.goal.setObjectName('missionDetail');self.goal.setWordWrap(True);info.addWidget(self.title);info.addWidget(self.goal);row.addLayout(info,1)
        self.go=QPushButton();self.go.setObjectName('playMission');self.go.setCursor(Qt.PointingHandCursor);self.go.clicked.connect(lambda:self.activated.emit(self.current));row.addWidget(self.go)
        root.addWidget(dock);self.map.selected.connect(self.select);self.select(current)
        accent='#7853AD' if child else '#355F72'
        self.setStyleSheet('''QFrame#missionDock{background:white;border:1px solid #E3DFE5;border-radius:22px;}
            QLabel#missionNumber{background:#F0E9DB;color:#7C7061;border-radius:14px;font-size:22px;font-weight:700;padding:14px;}
            QLabel#missionTitle{font-size:24px;font-weight:700;color:#283E3C;background:transparent;}
            QLabel#missionDetail{font-size:17px;color:#687571;background:transparent;}
            QPushButton#playMission{background:%s;color:white;border:0;border-bottom:4px solid %s;border-radius:18px;padding:12px 24px;min-height:32px;font-size:21px;font-weight:700;}
            QPushButton#playMission:hover{background:%s;} QPushButton#playMission:pressed{border-bottom-width:1px;padding-top:15px;} QPushButton#playMission:focus{border:3px solid #D1B87B;}
            '''%(accent,'#5B3C88' if child else '#234453',accent))

    def select(self,index):
        self.current=index;data=self.items[index];total=3 if self.child else len(data[4]);done=self.progress.get(data[0],0)
        self.index_label.setText('%02d'%(index+1));self.title.setText(data[1])
        unit='сөз' if self.child else 'реплика'
        steps='%s %s'%(total,unit) if self.preview else '%s / %s %s'%(min(done,total),total,unit)
        self.goal.setText(steps+' · '+data[2])
        self.index_label.setToolTip(('Үш сөз' if self.child else '%s реплика'%total) if self.preview else '%s / %s қадам аяқталды'%(min(done,total),total))
        self.go.setAccessibleDescription(self.goal.text())
        self.go.setText('Танысып көрейік →' if self.preview else 'Қайта ойнайық!' if self.child and done>=total else 'Ойнайық!' if self.child else 'Қайта жаттығу →' if done>=total else 'Жалғастыру →' if done else 'Оқиғаны бастау →')

    def set_reduced(self,value):self.map.set_reduced(value)


class SpeakingOrb(QWidget):
    def __init__(self,letter,reduced=False,parent=None):
        super().__init__(parent);self.letter=letter;self.reduced=reduced;self.active=False;self.phase=0
        self.setMinimumHeight(180);self.setAccessibleName('Жаттықтыратын дыбыс: '+letter)
        self.timer=QTimer(self);self.timer.setInterval(50);self.timer.timeout.connect(self.tick)
    def set_recording(self,active):
        self.active=active
        if active and not self.reduced and self.isVisible():self.timer.start()
        else:self.timer.stop()
        self.update()
    def tick(self):self.phase+=.08;self.update()
    def hideEvent(self,event):self.timer.stop();super().hideEvent(event)
    def showEvent(self,event):self.set_recording(self.active);super().showEvent(event)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);x,y=self.width()/2,self.height()/2;r=min(65,self.height()*.34)
        for i in (2,1):
            p.setBrush(Qt.NoBrush);p.setPen(QPen(QColor('#DAE6DF'),2));extra=i*17+(math.sin(self.phase+i)*4 if self.active and not self.reduced else 0);p.drawEllipse(QPointF(x,y),r+extra,r+extra)
        gradient=QLinearGradient(x-r,y-r,x+r,y+r);gradient.setColorAt(0,QColor('#527D83'));gradient.setColorAt(1,QColor('#274D60'))
        p.setPen(Qt.NoPen);p.setBrush(gradient);p.drawEllipse(QPointF(x,y),r,r)
        p.setPen(QColor('#FFF9E8'));font=QFont('Segoe UI');font.setPixelSize(52);font.setBold(True);p.setFont(font);p.drawText(QRectF(x-r,y-r,r*2,r*2),Qt.AlignCenter,self.letter);p.end()
