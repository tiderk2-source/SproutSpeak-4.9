"""Resolution-independent scenery and a hand-drawn guide. No downloaded assets."""
import math
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QPolygonF


def star(p, x, y, radius, color):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawPolygon(QPolygonF([
        QPointF(x + math.sin(i * math.pi / 5) * radius * (1 if i % 2 == 0 else .46),
                y - math.cos(i * math.pi / 5) * radius * (1 if i % 2 == 0 else .46))
        for i in range(10)]))


def landscape(p, width, height, phase=0, celebration=False):
    p.save()
    p.scale(width / 1180, height / 820)
    sky = QLinearGradient(0, 0, 0, 820)
    sky.setColorAt(0, QColor('#DDF4FB'))
    sky.setColorAt(.58, QColor('#F3FCED'))
    sky.setColorAt(1, QColor('#A5D3AA'))
    p.fillRect(QRectF(0, 0, 1180, 820), sky)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#FFF2B7'))
    p.drawEllipse(QRectF(905, 65, 160, 160))
    p.setBrush(QColor('#FFD777'))
    p.drawEllipse(QRectF(930, 90, 110, 110))
    # Slow movement is confined to the home screen; the exercise scene is still.
    for x, y, scale in [(100, 110, 1.0), (780, 185, .7), (1030, 270, .6)]:
        p.save()
        p.translate(x + math.sin(phase * .45 + x) * 12, y)
        p.scale(scale, scale)
        p.setBrush(QColor('#FFFFFF'))
        p.drawRoundedRect(QRectF(-55, 0, 145, 33), 18, 18)
        p.drawEllipse(QRectF(-35, -25, 65, 65))
        p.drawEllipse(QRectF(10, -42, 78, 78))
        p.restore()
    if celebration:
        for i, color in enumerate(('#F2B6BD', '#F5D5A0', '#F9E9AC', '#BCDDB0', '#B9DFEB', '#D1C4E8')):
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(color), 15))
            p.drawArc(QRectF(300+i*14, 130+i*14, 580-i*28, 540-i*28), 0, 180*16)
    p.setPen(Qt.NoPen)
    for color, points in [('#C3DFC2', (0, 490, 230, 325, 390, 530, 620, 440)),
                          ('#A6CEAC', (0, 600, 420, 430, 740, 650, 1180, 400)),
                          ('#87BB92', (0, 710, 420, 570, 680, 750, 1180, 620))]:
        x, y, a, b, c, d, e, f = points
        hill = QPainterPath(QPointF(x, y))
        hill.cubicTo(a, b, c, d, e, f)
        hill.lineTo(1180, 820); hill.lineTo(0, 820); hill.closeSubpath()
        p.setBrush(QColor(color)); p.drawPath(hill)
    path = QPainterPath(QPointF(570, 440))
    path.cubicTo(850, 560, 290, 600, 400, 820)
    path.lineTo(795, 820)
    path.cubicTo(470, 620, 970, 540, 610, 440)
    p.setBrush(QColor('#EDE5C1')); p.drawPath(path)
    for x, y, s in [(55, 500, 1.2), (1095, 515, 1), (175, 440, .55), (1010, 420, .5)]:
        p.save(); p.translate(x, y); p.scale(s, s)
        p.setBrush(QColor('#9C8062')); p.drawRoundedRect(QRectF(-12, -75, 24, 140), 9, 9)
        p.setBrush(QColor('#68A887')); p.drawEllipse(QRectF(-70, -205, 140, 180))
        p.setBrush(QColor('#83BD91')); p.drawEllipse(QRectF(-60, -210, 106, 125))
        p.setBrush(QColor('#A4CFA2')); p.drawEllipse(QRectF(-42, -197, 54, 65))
        p.restore()
    for x, y in [(45,730),(140,670),(240,770),(920,740),(1085,720),(1015,795),(315,690)]:
        p.setPen(QPen(QColor('#4C8B65'), 3)); p.drawLine(QPointF(x,y), QPointF(x,y+25))
        p.setPen(Qt.NoPen)
        for i in range(5):
            angle = i * math.tau / 5
            p.setBrush(QColor('#FFF8E5'))
            p.drawEllipse(QPointF(x+math.sin(angle)*9, y+math.cos(angle)*9), 7, 7)
        p.setBrush(QColor('#F1BE56')); p.drawEllipse(QPointF(x,y), 5, 5)
    for x, y, color in [(235,280,'#AF91D3'),(900,350,'#E6AF76')]:
        x += math.sin(phase * .8) * 14
        y += math.sin(phase) * 7
        wing = 9 + math.cos(phase*2)*3
        p.setBrush(QColor(color)); p.drawEllipse(QRectF(x-wing*2,y-8,wing*2,20))
        p.drawEllipse(QRectF(x,y-8,wing*2,20))
        p.setPen(QPen(QColor('#695A63'), 3)); p.drawLine(QPointF(x,y-5),QPointF(x,y+13))
        p.setPen(Qt.NoPen)
    p.restore()


def rabbit(p, phase=0, joy=False):
    """A friendly guide with a waving hand and leaf satchel."""
    p.setPen(Qt.NoPen)
    for x, angle in [(-42,-12),(37,10)]:
        p.save(); p.translate(x,-65); p.rotate(angle)
        p.setBrush(QColor('#FFF9ED')); p.drawRoundedRect(QRectF(-22,-104,44,116),22,22)
        p.setBrush(QColor('#EDB8B5')); p.drawRoundedRect(QRectF(-10,-88,20,75),10,10)
        p.restore()
    p.setBrush(QColor('#F7EDDA')); p.drawEllipse(QRectF(-60,25,120,116))
    for x in (-60,20):
        p.drawEllipse(QRectF(x,119,46,24))
    p.save(); p.translate(53,57); p.rotate(-35 + math.sin(phase*1.6)*23)
    p.setBrush(QColor('#FFF9ED')); p.drawRoundedRect(QRectF(-7,-61,26,78),13,13); p.restore()
    p.setBrush(QColor('#FFF9ED')); p.drawEllipse(QRectF(-85,-100,170,150))
    p.setBrush(QColor('#F1C3BB'))
    for x in (-62,38): p.drawEllipse(QRectF(x,-11,26,17))
    for x in (-32,24):
        p.setPen(QPen(QColor('#443E4C'), 5, Qt.SolidLine, Qt.RoundCap))
        if joy: p.drawArc(QRectF(x-5,-30,20,19),10*16,160*16)
        else:
            p.setPen(Qt.NoPen); p.setBrush(QColor('#443E4C')); p.drawEllipse(QRectF(x,-29,10,16))
    p.setPen(Qt.NoPen); p.setBrush(QColor('#CF9397')); p.drawEllipse(QRectF(-7,-5,14,10))
    p.setPen(QPen(QColor('#67505B'),3,Qt.SolidLine,Qt.RoundCap)); p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(-13,0,26,20),190*16,160*16)
    p.setPen(QPen(QColor('#6D9279'),7)); p.drawLine(QPointF(-42,47),QPointF(40,108))
    p.setPen(Qt.NoPen); p.setBrush(QColor('#5F9875')); p.drawRoundedRect(QRectF(4,77,48,42),12,12)
    p.setBrush(QColor('#C3DFA2')); p.drawEllipse(QRectF(18,87,20,11))
