"""Original vector scenery for the two learning worlds."""
import math
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF, QLinearGradient


def box(p,x,y,w,h,color,r=4):
    p.setPen(Qt.NoPen);p.setBrush(QColor(color));p.drawRoundedRect(QRectF(x,y,w,h),r,r)


def oval(p,x,y,w,h,color):
    p.setPen(Qt.NoPen);p.setBrush(QColor(color));p.drawEllipse(QRectF(x,y,w,h))


def poly(p,points,color):
    p.setPen(Qt.NoPen);p.setBrush(QColor(color));p.drawPolygon(QPolygonF([QPointF(x,y) for x,y in points]))


def tree(p,x,y,size=1,fruit=False):
    p.save();p.translate(x,y);p.scale(size,size)
    oval(p,-19,20,42,9,'#8EAE95');box(p,-3,-4,6,27,'#9B7255',2)
    oval(p,-23,-30,31,34,'#4F886B');oval(p,-5,-38,32,42,'#6AA078');oval(p,-20,-34,30,29,'#89B387')
    if fruit:
        for x,y in [(-12,-18),(12,-14),(1,-28)]:oval(p,x,y,7,8,'#F0AA61')
    p.restore()


def cloud(p,x,y,size=1):
    p.save();p.translate(x,y);p.scale(size,size)
    oval(p,-26,0,45,15,'#FFFFFF');oval(p,-13,-10,27,25,'#FFFFFF');oval(p,6,-3,27,18,'#FFFFFF');p.restore()


def landmark(p,index,child=True):
    """A little place, with its own scene, in a 100 by 90 space."""
    oval(p,5,73,91,13,'#CAD7BE' if child else '#B8CDD0')
    if index in ((1,2,5) if child else (8,)):
        tree(p,22,51,.75,index==2);tree(p,73,45,.9,index==2)
        if child and index==5:
            poly(p,[(26,78),(52,30),(83,78)],'#D49162');poly(p,[(52,30),(64,78),(83,78)],'#AD704F')
            poly(p,[(39,78),(52,49),(64,78)],'#584E71');box(p,27,77,57,3,'#F0CCA3',1)
        elif not child:
            box(p,33,62,42,5,'#BB8964',1);box(p,33,53,42,6,'#D7AF83',1)
            box(p,38,67,3,11,'#55747B',1);box(p,67,67,3,11,'#55747B',1)
        else:tree(p,50,63,.72,index==2)
        if child and index==1:
            oval(p,6,74,12,6,'#E5CBB0');poly(p,[(5,75),(8,67),(12,74),(15,68),(18,77)],'#92745F')
    elif child and index==3:
        oval(p,4,6,25,25,'#EAC789');oval(p,8,7,5,5,'#D3B073');oval(p,16,20,8,6,'#D3B073')
        p.save();p.translate(57,39);p.rotate(22)
        poly(p,[(-10,22),(0,45),(10,22)],'#F2B76F');poly(p,[(-5,21),(0,36),(5,21)],'#FFE8A7')
        poly(p,[(-12,0),(-24,26),(-9,22)],'#7D71AF');poly(p,[(12,0),(24,26),(9,22)],'#7D71AF')
        box(p,-14,-27,28,53,'#FEFAEE',14);poly(p,[(-12,-16),(0,-33),(12,-16)],'#BB94C8')
        oval(p,-9,-12,18,18,'#6594AC');oval(p,-5,-10,6,6,'#CAE5E7');box(p,-10,15,20,4,'#C9A4CB',2);p.restore()
        for x,y in [(85,15),(23,56),(84,65)]:
            poly(p,[(x,y-4),(x+2,y-1),(x+5,y),(x+2,y+2),(x,y+5),(x-2,y+2),(x-4,y),(x-1,y-1)],'#CA9B4B')
    elif not child and index in (2,3,5,6):
        if index==2:
            box(p,13,44,21,28,'#E8C39A',2);box(p,18,49,11,18,'#5C8591',1)
            box(p,61,7,5,67,'#6B7B78',1)
            poly(p,[(36,16),(79,16),(89,26),(79,36),(36,36)],'#456B7C')
            poly(p,[(38,43),(78,43),(78,59),(38,59),(28,51)],'#B57F58')
            box(p,44,24,27,3,'#FAF2DF',1);box(p,43,50,24,3,'#FAF2DF',1)
        elif index==3:
            box(p,10,46,80,7,'#AC835F',2);box(p,18,52,5,24,'#7B6757',1);box(p,79,52,5,24,'#7B6757',1)
            for x,y,c in [(20,15,'#607D92'),(60,23,'#B57F66')]:
                box(p,x-2,y+16,22,34,c,9);oval(p,x,y,18,21,'#E9BC93');oval(p,x-1,y-2,20,9,'#524C4A')
            box(p,36,3,35,20,'#FEFBEE',8);poly(p,[(40,20),(39,27),(48,20)],'#FEFBEE')
            for x in (45,53,61):oval(p,x,11,3,3,'#77958D')
        elif index==5:
            box(p,27,3,46,76,'#395B70',10);box(p,31,9,38,60,'#E6F1EE',7);box(p,43,5,14,4,'#395B70',2)
            box(p,37,23,26,18,'#ACCBC6',7);poly(p,[(42,37),(42,45),(51,38)],'#ACCBC6')
            oval(p,44,51,12,12,'#D59D70');box(p,44,73,12,2,'#D4E5E6',1)
            p.setPen(QPen(QColor('#8FAEAA'),2,Qt.SolidLine,Qt.RoundCap));p.drawArc(QRectF(11,22,17,30),110*16,140*16);p.drawArc(QRectF(73,22,17,30),-70*16,140*16)
        else:
            box(p,19,27,65,48,'#B7835B',8);box(p,37,16,28,14,'#506D75',4);box(p,42,20,18,8,'#EBDCC5',2)
            box(p,28,27,6,48,'#E9C696',1);box(p,70,27,6,48,'#E9C696',1);box(p,45,42,17,12,'#658A8D',2)
            for x in (28,70):oval(p,x,73,8,8,'#476675')
            poly(p,[(4,21),(18,13),(29,17),(17,22),(22,29),(17,31),(11,25)],'#6F92A1')
    else:
        cafe=not child and index==0;shop=not child and index==1;office=not child and index==4;library=not child and index==9;school=child and index==4
        color='#EED7AF' if child else '#D7B48E' if cafe or shop else '#789BA4' if office or library else '#D7BEA0'
        box(p,18,28,68,49,color,3);box(p,18,73,68,5,'#9A9278',1)
        if office or library:
            box(p,18,12,68,18,color,3);box(p,14,8,76,6,'#345A6D',2)
            if library:poly(p,[(10,10),(52,-1),(93,10)],'#567D8A')
            for x in (27,46,65):
                for y in (22,39):box(p,x,y,11,12,'#D8E7E3',1);box(p,x,y+10,11,2,'#527581',0)
        elif cafe or shop:
            box(p,14,14,76,14,'#456B78' if cafe else '#7E9471',3)
            # Steam on the café sign; leaves on the grocery sign.
            if cafe:
                box(p,46,19,10,6,'#FAF0DA',2);p.setPen(QPen(QColor('#FAF0DA'),1));p.drawArc(QRectF(55,19,5,5),-90*16,180*16)
            else:
                oval(p,43,18,9,5,'#EAF0D9');oval(p,52,18,9,5,'#EAF0D9')
            box(p,14,30,76,13,'#FFF3D8',2)
            for x in range(15,89,14):box(p,x,30,7,13,'#BC825F' if cafe else '#88A27A',1)
            box(p,25,47,24,23,'#83ABAF',1);box(p,28,49,3,18,'#C6DBD4',0)
            box(p,60,47,16,26,'#4B707A',1);box(p,63,49,10,16,'#A5C8CA',1)
            tree(p,7,61,.35);box(p,2,68,13,12,'#A97E5A',2)
        else:
            box(p,23,14,10,18,'#C6946C',2);poly(p,[(10,31),(51,4),(94,31)],'#B58662' if not school else '#9180AF')
            poly(p,[(51,4),(94,31),(86,31),(51,10),(17,32),(10,31)],'#D9A477' if not school else '#B5A0CC')
            box(p,27,41,13,17,'#8EB7C2',3);box(p,68,41,11,17,'#8EB7C2',3)
            box(p,32,41,2,17,'#FAEBD1',0);box(p,27,49,13,2,'#FAEBD1',0)
        if not cafe and not shop:
            box(p,46,53,16,24,'#7A6C6C',7);oval(p,57,65,2,2,'#EBD4A0')
        if school:
            box(p,51,-3,2,13,'#756487',1);poly(p,[(53,-3),(69,1),(53,5)],'#C09DD4')
        if not child and library:
            for i,c in enumerate(['#D6AA7F','#A1B7AD','#E3D4AB']):box(p,4+i*5,55-i*2,4,19+i*2,c,1)
        if child and index==0:
            for x in (6,87):box(p,x,61,3,17,'#D6B48C',1)
            box(p,1,65,15,3,'#D6B48C',1);box(p,85,65,15,3,'#D6B48C',1)


def landscape(p,w,h,child=True,phase=0):
    gradient=QLinearGradient(0,0,w,h)
    gradient.setColorAt(0,QColor('#EEF4E4' if child else '#234D60'));gradient.setColorAt(1,QColor('#DCE9D2' if child else '#346D73'))
    p.fillRect(QRectF(0,0,w,h),gradient)
    if child:
        oval(p,w*.48,-h*.32,w*.7,h*.76,'#E5EECF');oval(p,-w*.14,h*.80,w*.9,h*.45,'#C5DBB7')
        river=QPainterPath(QPointF(w*.71,-20));river.cubicTo(w*.48,h*.4,w*1.05,h*.6,w*.88,h+30)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor('#B7D7CF'),max(36,w*.045),Qt.SolidLine,Qt.RoundCap));p.drawPath(river)
        p.setPen(QPen(QColor('#D4E9DD'),2));p.drawPath(river)
        for x,y,s in [(.08,.12,.65),(.46,.06,.85),(.94,.44,.6)]:cloud(p,w*x+math.sin(phase*.3)*3,h*y,s)
        for i in range(9):
            x=w*(.04+i*.113);y=h*(.92 if i%2 else .10)
            box(p,x,y,2,9,'#87A876',1);oval(p,x-3,y-2,8,6,'#FAF4D8');oval(p,x,y,2,2,'#DAB766')
    else:
        # Broad city blocks and a riverfront, rather than a graph-paper grid.
        for x,y,bw,bh in [(.02,.05,.16,.35),(.24,.03,.13,.40),(.44,.04,.13,.39),(.64,.04,.14,.37),(.84,.03,.14,.38),(.23,.59,.15,.34),(.43,.59,.15,.34),(.64,.59,.14,.35),(.84,.59,.14,.34)]:
            box(p,w*x,h*y,w*bw,h*bh,'#477984',16);box(p,w*x+3,h*y+3,w*bw-6,h*bh-6,'#396774',14)
        river=QPainterPath(QPointF(-30,h*.78));river.cubicTo(w*.14,h*.62,w*.10,h*1.14,w*.38,h*1.1)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor('#74A5A9'),max(30,w*.055),Qt.SolidLine,Qt.RoundCap));p.drawPath(river)
        for i in range(6):
            x=w*(.20+i*.125);y=h*.50
            oval(p,x,y,14,10,'#6E9C8C');oval(p,x+3,y-3,9,9,'#99B7A1')
