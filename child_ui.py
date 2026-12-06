"""A short, calm play session: choose, repeat, celebrate, take a break."""
import math
import random
import time
from uuid import uuid4

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton,
    QSizePolicy, QStackedWidget, QVBoxLayout, QWidget, QFrame, QScrollArea,
)

from db import DatabaseError
from meadow import landscape, rabbit, star
from learning_content import CHILD_CHAPTERS
from journey_widgets import SceneArt, AdaptivePair, RouteStrip
from design_system import StepDots,Emblem,CardGrid,card as surface,ask

WORD_PICTURES={'әже':'👵','әке':'👨','ана':'👩','үй':'🏠','ағаш':'🌳','қоян':'🐰','кірпі':'🦔',
    'өрік':'🍑','жүзім':'🍇','күн':'☀️','ұшақ':'✈️','жұлдыз':'⭐','қалам':'🖊️','дәптер':'📓',
    'кітап':'📚','су':'💧','гүл':'🌷','көл':'🏞️','қала':'🏙️','ғарыш':'🚀','аң':'🦊',
    'доп':'⚽','мектеп':'🏫','дос':'🧑‍🤝‍🧑','нан':'🍞','сүт':'🥛','алмұрт':'🍐','балық':'🐟','мысық':'🐈','ит':'🐕'}


STYLE = """
#childWorld QWidget { background: transparent; }
QWidget#childWorld { background: transparent; color: #302744; }
#childWorld QWidget#kidCanvas { background: rgba(255, 253, 247, 242); border-radius: 32px; }
#childWorld QLabel { background: transparent; color: #302744; font-size: 24px; }
#childWorld QLabel#kidBrand { color: #6B55B8; font-size: 22px; font-weight: 700; }
#childWorld QLabel#kidTitle { font-size: 38px; font-weight: 700; }
#childWorld QLabel#kidWord { font-size: 52px; font-weight: 700; }
#childWorld QWidget#practiceStage {background:#F1F4E8;border:1px solid #DEE7D3;border-radius:30px;}
#childWorld QLabel#kidHint { color: #695D7A; font-size: 22px; }
#childWorld QLabel#kidStars { color: #B77A14; font-size: 36px; }
#childWorld QLabel#kidTilePicture { font-family: 'Segoe UI Emoji'; font-size: 64px; }
#childWorld QLabel#kidTileWord { font-size: 26px; font-weight: 600; }
#childWorld QFrame#kidCard { background: white; border: 1px solid #ECE3EF; border-radius: 32px; }
#childWorld QPushButton { background: #FFFFFF; color: #49365D; border: 2px solid #E8DFF0;
    border-radius: 22px; padding: 8px 20px; min-height: 36px; font-size: 22px; font-weight: 600; }
#childWorld QPushButton:hover { border-color: #7655BE; background: #F3EDFC; }
#childWorld QPushButton:focus { border: 3px solid #51358C; }
#childWorld QPushButton:pressed { background: #E8DFF7; }
#childWorld QPushButton#kidPrimary { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #9166CF,stop:1 #6F48AE); color: white; border-color: #7153B6;
    min-height: 54px; font-size: 28px; border-radius: 26px; }
#childWorld QPushButton#kidPrimary:hover { background: #6143A5; }
#childWorld QPushButton:disabled { background: #EDE7F4; color: #827590; border-color: #EDE7F4; }
#childWorld QPushButton#kidPrimary:disabled { background: #EDE7F4; color: #695D7A; border-color: #EDE7F4; }
#childWorld QPushButton#kidQuiet { background: transparent; border-color: transparent; font-size: 18px; }
#childWorld QPushButton#kidQuiet:focus { border-color: #7153B6; }
#childWorld QPushButton#kidHeader {font-size:18px;min-height:28px;padding:5px 14px;border-radius:14px;}
#childWorld QPushButton#kidReturn { font-size: 18px; min-height: 32px; border-color: #7153B6; }
#childWorld QPushButton#kidMotion { font-size: 18px; min-height: 32px; }
#childWorld QLabel#kidJourney { color: #3C624D; font-size: 20px; font-weight: 600; }
#childWorld QPushButton#kidTile { text-align: center; font-size: 26px; border-radius: 26px; min-height: 160px; }
#childWorld QPushButton#kidSound { text-align: center; font-size: 48px; font-weight: 700; border-radius: 26px; min-height: 128px; color: #6B55C4; }
"""


def label(value, name='kidHint'):
    item = QLabel(value)
    item.setObjectName(name)
    item.setTextFormat(Qt.PlainText)
    item.setAlignment(Qt.AlignCenter)
    item.setWordWrap(True)
    return item


def action_icon(symbol, primary=False):
    """Draw navigation symbols instead of relying on font fallback."""
    pixmap = QPixmap(56, 56)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(2, 2)
    color = QColor('white' if primary else '#7153B6')
    p.setPen(QPen(color, 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    if symbol == 'eye':
        p.drawEllipse(QRectF(2, 6, 24, 16))
        p.setBrush(color)
        p.drawEllipse(QRectF(10, 10, 8, 8))
    elif symbol == 'speaker':
        p.drawPolyline(QPolygonF([QPointF(4,10),QPointF(9,10),QPointF(15,5),QPointF(15,23),QPointF(9,18),QPointF(4,18),QPointF(4,10)]))
        p.drawArc(QRectF(12,6,12,16),-60*16,120*16)
    elif symbol == '⌂':
        p.drawPolyline(QPolygonF([QPointF(3, 12), QPointF(14, 3), QPointF(25, 12)]))
        p.drawPolyline(QPolygonF([QPointF(6, 10), QPointF(6, 25), QPointF(22, 25), QPointF(22, 10)]))
        p.drawRect(QRectF(11, 17, 6, 8))
    elif symbol == 'mic':
        p.drawRoundedRect(QRectF(10, 2, 8, 15), 4, 4)
        p.drawArc(QRectF(6, 6, 16, 16), 180 * 16, 180 * 16)
        p.drawLine(QPointF(14, 22), QPointF(14, 26))
        p.drawLine(QPointF(10, 26), QPointF(18, 26))
    elif symbol == '✓':
        p.drawPolyline(QPolygonF([QPointF(4, 14), QPointF(11, 22), QPointF(24, 6)]))
    elif symbol == '▦':
        for x in (3, 16):
            for y in (3, 16):
                p.drawRoundedRect(QRectF(x, y, 9, 9), 2, 2)
    elif symbol == '▶':
        p.setBrush(color)
        p.drawPolygon(QPolygonF([QPointF(7, 3), QPointF(24, 14), QPointF(7, 25)]))
    else:
        points = [QPointF(14 + math.cos(i * math.pi / 5 - math.pi / 2) * (12 if i % 2 == 0 else 5),
                         14 + math.sin(i * math.pi / 5 - math.pi / 2) * (12 if i % 2 == 0 else 5)) for i in range(10)]
        p.drawPolygon(QPolygonF(points))
    p.end()
    return QIcon(pixmap)


def button(value, callback, name=''):
    symbol = value[:1] if value[:1] in ('⌂', '✓', '▦', '▶', '★') else None
    item = QPushButton(value[1:].strip() if symbol else value)
    if symbol:
        item.setIcon(action_icon(symbol, name == 'kidPrimary'))
        item.setIconSize(QSize(28, 28))
    item.setObjectName(name)
    item.setAccessibleName(value)
    item.setCursor(Qt.PointingHandCursor)
    item.clicked.connect(lambda checked=False: callback())
    return item


class MovingPicture(QWidget):
    """Vector apple / familiar word picture; animations stop when hidden."""
    def __init__(self, exercise=None, reduced=False, parent=None):
        super().__init__(parent)
        self.exercise = exercise or {'word': 'алма', 'emoji': '🍎'}
        self.reduced = reduced
        self.phase = 0.0
        self.bounce = 0.0
        self.joy = False
        self.setMinimumSize(160, 150)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAccessibleName(self.exercise['word'])
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.timer = QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self.tick)
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(1050)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setEasingCurve(QEasingCurve.Linear)
        self.animation.valueChanged.connect(self.animate)

    def tick(self):
        self.phase += 0.055
        self.update()

    def animate(self, value):
        self.bounce = abs(math.sin(float(value) * math.pi * 2)) * (1 - float(value) * .45)
        self.update()

    def cheer(self, final=False):
        self.joy = final
        if not self.reduced:
            self.animation.stop()
            self.animation.start()
        self.update()

    def set_reduced(self, value):
        self.reduced = value
        if value:
            self.timer.stop()
            self.animation.stop()
            self.bounce = 0
        elif self.isVisible() and self.exercise['word'] == '__guide__':
            self.timer.start()
        self.update()

    def showEvent(self, event):
        if not self.reduced and self.exercise['word'] == '__guide__':
            self.timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self.timer.stop()
        self.animation.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        guide = self.exercise['word'] == '__guide__'
        size = min(self.width(), self.height() * .82, 380 if guide else 310)
        p.translate(self.width() / 2, self.height() / 2)
        p.scale(size / 300, size / 300)
        p.setPen(Qt.NoPen)
        if not guide:
            p.setBrush(QColor('#F0E8F8'))
            p.drawEllipse(QRectF(-129, -129, 258, 258))
        p.setBrush(QColor(69, 104, 79, 35))
        p.drawEllipse(QRectF(-80, 137 if guide else 108, 160, 16))
        drift = 0 if self.reduced or not guide else math.sin(self.phase) * 7
        p.translate(0, drift - self.bounce * 48)
        p.rotate(0 if self.reduced else math.sin(self.phase * .8) * 3)
        p.scale(1 + self.bounce * .12, 1 + self.bounce * .12)
        if guide:
            rabbit(p, 0 if self.reduced else self.phase, self.joy)
        elif self.exercise['word'].casefold() in ('үй','ағаш'):
            from experience import place
            p.save();p.translate(-115,-100);p.scale(2.3,2.3);place(p,0 if self.exercise['word'].casefold()=='үй' else 1,True);p.restore()
        elif self.exercise['word'].casefold() == 'қоян':
            rabbit(p,0,self.joy)
        elif self.exercise['word'].casefold() == 'алма':
            p.setPen(QPen(QColor('#74513D'), 10, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(0, -62), QPointF(9, -102))
            p.setPen(Qt.NoPen)
            leaf = QPainterPath(QPointF(2, -85))
            leaf.cubicTo(12, -120, 53, -121, 66, -102)
            leaf.cubicTo(49, -76, 23, -72, 2, -85)
            p.setBrush(QColor('#7EB769'))
            p.drawPath(leaf)
            shape = QPainterPath(QPointF(0, -64))
            shape.cubicTo(-99, -112, -131, -10, -79, 67)
            shape.cubicTo(-51, 106, -28, 96, 0, 90)
            shape.cubicTo(35, 104, 63, 91, 84, 52)
            shape.cubicTo(126, -34, 79, -111, 0, -64)
            gradient = QLinearGradient(-80, -90, 75, 100)
            gradient.setColorAt(0, QColor('#FF7C79'))
            gradient.setColorAt(.5, QColor('#ED4E64'))
            gradient.setColorAt(1, QColor('#CF3159'))
            p.setBrush(gradient)
            p.drawPath(shape)
            p.setBrush(QColor(255, 255, 255, 100))
            p.drawEllipse(QRectF(-65, -53, 19, 38))
            p.setBrush(QColor('#4B2746'))
            for x in (-32, 27):
                if self.joy:
                    p.setPen(QPen(QColor('#4B2746'), 5, Qt.SolidLine, Qt.RoundCap))
                    p.drawArc(QRectF(x - 7, -3, 17, 15), 15 * 16, 150 * 16)
                    p.setPen(Qt.NoPen)
                else:
                    p.drawEllipse(QRectF(x, -3, 10, 15))
            p.setPen(QPen(QColor('#6C2947'), 4, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(-15, 12, 35, 28), 190 * 16, 160 * 16)
        else:
            font = QFont('Segoe UI Emoji')
            font.setPixelSize(144)
            p.setFont(font)
            p.setPen(QColor('#49365D'))
            p.drawText(QRectF(-118, -105, 236, 210), Qt.AlignCenter,
                       self.exercise.get('emoji') or WORD_PICTURES.get(self.exercise['word'].casefold()) or self.exercise.get('letter','Сөз'))
        p.end()


class Confetti(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.timer = QTimer(self)
        self.timer.setInterval(25)
        self.timer.timeout.connect(self.tick)
        self.particles = []
        self.hide()

    def start(self):
        self.started = time.monotonic()
        self.particles = [(random.random(), random.uniform(-.4, .15), random.uniform(.22, .55),
                           random.uniform(0, 6), random.choice(['#BDA4EE', '#EAC45D', '#8BBDA9', '#F2A694']))
                          for _ in range(70)]
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self.timer.start()

    def tick(self):
        if time.monotonic() - self.started > 2.8:
            self.timer.stop()
            self.hide()
        else:
            self.update()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        elapsed = time.monotonic() - self.started
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for x, y, speed, phase, color in self.particles:
            p.save()
            p.translate(x * self.width() + math.sin(elapsed * 3 + phase) * 30,
                        (y + elapsed * speed) * self.height())
            p.rotate(elapsed * 95 + phase * 40)
            star(p, 0, 0, 9, color)
            p.restore()
        # A single expanding star burst, without flashing or blocking buttons.
        if elapsed < 1.4:
            p.setOpacity(max(0, 1-elapsed/1.4))
            for index in range(12):
                angle = index * math.tau / 12
                radius = 35 + elapsed * 220
                star(p, self.width()/2 + math.cos(angle)*radius,
                     self.height()*.42 + math.sin(angle)*radius, 12, '#C68B22')
        p.end()


class ChildWorld(QWidget):
    def __init__(self, app, page='home', arg=None):
        super().__init__()
        self.app = app
        self.setObjectName('childWorld')
        self.setStyleSheet(STYLE)
        self.reduced = getattr(app, 'child_reduced_motion', False)
        self.exercises = app.db.visible_exercises(app.actor)
        progress = app.db.story_progress(app.actor)
        self.chapter_index = next((i for i, chapter in enumerate(CHILD_CHAPTERS) if progress.get(chapter[0], 0) < 3), 0)
        self.chapter = CHILD_CHAPTERS[self.chapter_index]
        if page in ('chapter','intro'):
            self.chapter=next((c for c in CHILD_CHAPTERS if c[0]==arg),self.chapter)
            self.chapter_index=CHILD_CHAPTERS.index(self.chapter)
        self.page = page
        self.count = 0
        self.saved = False
        self.request_id = str(uuid4())
        self.completed = False
        self.busy = False
        self.voice_result = None
        self.pictures = []
        self.scene_phase = 0
        self.celebrating = False
        self.scene_timer = QTimer(self)
        self.scene_timer.setInterval(50)
        self.scene_timer.timeout.connect(self.scene_tick)
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 10, 20, 14)
        root.setSpacing(10)
        header = QHBoxLayout()
        self.home_button = button('⌂  Саяхат', self.go_home,'kidHeader')
        self.home_button.setAccessibleName('Басты бетке оралу')
        header.addWidget(label('SproutSpeak', 'kidBrand'))
        header.addStretch()
        header.addWidget(self.home_button)
        words=button('Сөздерім',lambda:app.show_page('library'),'kidHeader');header.addWidget(words)
        self.parent_button = None
        account = getattr(app, 'account', None)
        if isinstance(account, dict) and app.actor.get('_parent_session') == account.get('id') and account.get('id'):
            self.parent_button = button('Ата-ана', app.return_to_adult, 'kidReturn')
            header.addWidget(self.parent_button)

        self.motion_button = button('', self.toggle_motion, 'kidMotion')
        self.motion_button.setCheckable(True)
        self.motion_caption()
        self.motion_button.hide()

        header.addWidget(button('Көмек', lambda:app.open_assistant(getattr(self,'exercise',None)), 'kidQuiet'))
        root.addLayout(header)
        self.body = QStackedWidget()
        root.addWidget(self.body, 1)
        self.confetti = Confetti(self)
        if page == 'practice':
            self.exercise = next((e for e in self.exercises if arg and e['id'] == arg.get('id')), None)
            if self.exercise is None:
                raise ValueError('Жаттығу қолжетімсіз.')
            self.practice()
        elif page == 'library':
            self.library(arg)
        elif page == 'chapter':
            self.chapter_page()
        elif page == 'intro':
            self.introduction()
        elif page == 'sounds':
            self.sounds()
        elif page == 'results':
            self.collection()
        else:
            self.home()

    def motion_caption(self):
        self.motion_button.setText('Қимыл: өшірулі' if self.reduced else 'Қимыл: қосулы')
        self.motion_button.setChecked(not self.reduced)
        self.motion_button.setAccessibleName('Қимылды қосу' if self.reduced else 'Қимылды тоқтату')

    def toggle_motion(self):
        self.set_motion(not self.reduced)

    def set_motion(self, reduced):
        if self.app.attempt(lambda: self.app.db.set_reduced_motion(self.app.actor, reduced)) is False:
            self.motion_caption()
            return
        self.reduced = reduced
        self.app.child_reduced_motion = reduced
        for picture in self.pictures:
            picture.set_reduced(reduced)
        if reduced:
            self.scene_timer.stop()
            self.confetti.hide()
        elif self.isVisible() and self.page == 'home':
            self.scene_timer.start()
        self.motion_caption()
        self.update()

    def scene_tick(self):
        self.scene_phase += .035
        self.update()

    def showEvent(self, event):
        if not self.reduced and self.page == 'home':
            self.scene_timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self.scene_timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor('#FFF8EF'))
        p.setPen(Qt.NoPen); p.setBrush(QColor('#E9F0DD'))
        p.drawEllipse(QRectF(-60, self.height()-85, self.width()+120, 170))
        p.end()

    def canvas(self):
        page = QWidget()
        if self.page != 'home':
            page.setObjectName('kidCanvas')
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 12, 30, 16)
        layout.setSpacing(8)
        self.body.addWidget(page);self.body.setCurrentWidget(page)
        return page, layout

    def picture(self, exercise, parent, height=None):
        picture = MovingPicture(exercise, self.reduced, parent)
        if height:
            picture.setFixedHeight(height)
        self.pictures.append(picture)
        return picture

    def featured(self):
        selected = [next((e for e in self.exercises if e['word'].casefold() == word), None) for word in self.chapter[3]]
        return [e for e in selected if e] or self.exercises[:3]

    def begin(self, first=None):
        items = ([first] + [e for e in self.featured() if e['id'] != first['id']])[:3] if first else self.featured()
        if not items:
            return
        self.app.child_session = {'ids': [e['id'] for e in items], 'done': [], 'chapter': self.chapter[0] if first is None else None}
        self.app.show_page('practice', items[0])

    def home(self):
        from web_journey import WebJourneyBoard as JourneyBoard
        page,layout=self.canvas();self.home_button.hide();layout.setContentsMargins(4,4,4,4)
        top=QHBoxLayout();top.addWidget(label('Сөздер әлемі','kidTitle'),1)
        from quick_practice import daily_words
        actor=self.app.actor
        goal=self.app.db.child_plan(actor,actor['id'])['daily_goal']
        done=daily_words(self.app.db.speech_for(actor,actor['id'],limit=None),self.app.db.results_for(actor,actor['id']))
        daily=label('✓ Мақсатыңа жеттің!' if done>=goal else f'Бүгін {done} / {goal} сөз','kidQuiet')
        daily.setStyleSheet('font-size:18px;color:#5C6C45;background:#EDF2E3;border-radius:14px;padding:8px 12px;')
        daily.setToolTip('Бүгін аяқталған әр сөз бір рет есептеледі. Бұл айтылым бағасы емес.');top.addWidget(daily)
        top.addWidget(button('Жетістіктерім',lambda:self.app.show_page('results'),'kidQuiet'));layout.addLayout(top)
        progress=self.app.db.story_progress(self.app.actor)
        board=JourneyBoard(CHILD_CHAPTERS,progress,self.chapter_index,True,reduced=self.reduced)
        self.pictures.append(board)
        def select(index):
            self.chapter_index=index;self.chapter=CHILD_CHAPTERS[index]
        board.selected.connect(select)
        board.activated.connect(lambda index:self.app.show_page('chapter',CHILD_CHAPTERS[index][0]))
        layout.addWidget(board,1)

    def go_home(self):
        if self.page=='practice' and not self.completed:
            self.app.stop_audio()
            if hasattr(self,'voice'):self.voice.cancel_job()
            for picture in self.pictures:picture.set_reduced(True)
            agreed=ask(self.app,'Ойынды тоқтатамыз ба?','Сақталған сөздерің жоғалмайды.','Саяхатқа оралу','sprout')
            if not agreed:
                for picture in self.pictures:picture.set_reduced(self.reduced)
                return
        self.app.show_page('home')

    def chapter_page(self):
        page,layout=self.canvas()
        from visual_components import SceneBanner
        layout.addWidget(SceneBanner(self.chapter[1],'Тап. Тыңда. Айт.',True,110,'ЖАҢА МЕКЕН'))
        items=self.featured()
        steps=StepDots(len(items),0,True);layout.addWidget(steps)
        cards=CardGrid(3)
        for i,exercise in enumerate(items):
            tile,body=surface(tone='softCard');body.addWidget(label(str(i+1),'kidJourney'))
            body.addWidget(self.picture(exercise,tile,height=160));body.addWidget(label(exercise['word'].capitalize(),'kidTileWord'))
            cards.add(tile)
        layout.addWidget(cards,1)
        layout.addWidget(button('▶  Жолға шығайық!',lambda:self.app.show_page('intro',self.chapter[0]),'kidPrimary'))

    def introduction(self):
        page,layout=self.canvas()
        layout.addWidget(label('Қоянмен бірге көмектесейік!','kidTitle'))
        layout.addWidget(label(self.chapter[2]))
        from lesson_stage import LessonStage
        stage=LessonStage(page);guide=self.picture({'word':'__guide__','emoji':'🐰'},stage,height=220);stage.row.addWidget(guide,1);layout.addWidget(stage,1)
        layout.addWidget(label(' · '.join(e['word'].capitalize() for e in self.featured()),'kidJourney'))
        layout.addWidget(button('▶  Бастайық!',self.begin,'kidPrimary'))

    def sounds(self):
        from db import SPECIAL
        page,layout=self.canvas()
        from visual_components import SceneBanner
        layout.addWidget(SceneBanner('Дыбысты таңда','Қай дыбыспен ойнаймыз?',True,105,'СӨЗДЕР САНДЫҒЫ'))
        grid=QGridLayout();grid.setSpacing(20)
        for i,sound in enumerate(SPECIAL):
            tile=button(sound,lambda v=sound:self.app.show_page('library',{'letter':v}),'kidSound');tile.setMinimumHeight(128)
            grid.addWidget(tile,i//3,i%3)
        layout.addLayout(grid,1)

    def library(self,arg):
        from web_catalog import WebCatalog
        page,layout=self.canvas();layout.setContentsMargins(4,4,4,4)
        options=arg if isinstance(arg,dict) else {};assigned=options.get('assigned',False)
        tabs=QHBoxLayout()
        tabs.addWidget(button('Барлығы',lambda:self.app.show_page('library')))
        tabs.addWidget(button('Жоспарым',lambda:self.app.show_page('library',{'assigned':True})))
        tabs.addWidget(button('Дыбыстар',lambda:self.app.show_page('sounds')));layout.addLayout(tabs)
        exercises=self.exercises
        if assigned:
            from quick_practice import planned_exercises
            exercises=planned_exercises(exercises,self.app.db.child_plan(self.app.actor,self.app.actor['id']))
        catalog=WebCatalog(exercises,True,options.get('letter'),self.reduced);self.pictures.append(catalog)
        def open_word(eid):
            exercise=next((e for e in exercises if e['id']==eid),None)
            if exercise:self.begin(exercise)
        catalog.activated.connect(open_word);layout.addWidget(catalog,1)

    def practice(self):
        page, layout = self.canvas()
        session = getattr(self.app, 'child_session', None)
        if session and self.exercise['id'] in session['ids']:
            step = session['ids'].index(self.exercise['id']) + 1
        heading=QHBoxLayout();heading.addWidget(label('Тап. Тыңда. Айт.','kidTitle'),1)
        if session and self.exercise['id'] in session['ids']:heading.addWidget(label('Ойын %s / %s'%(step,len(session['ids'])),'kidJourney'))
        layout.addLayout(heading)
        count=len(session['ids']) if session else 1
        current=session['ids'].index(self.exercise['id']) if session and self.exercise['id'] in session['ids'] else 0
        layout.addWidget(StepDots(count,current,True))
        page.setObjectName('practiceStage')
        from lesson_stage import LessonStage
        stage=LessonStage(page);stage.setMinimumHeight(175);stage.setMaximumHeight(200);self.hero=self.picture(self.exercise,stage,height=140)
        stage.row.addWidget(self.hero,1)
        word=label(self.exercise['word'].capitalize(),'kidWord');word.setStyleSheet('background:rgba(255,253,242,235);border-radius:24px;padding:14px;color:#334B35;');stage.row.addWidget(word,1)
        layout.addWidget(stage,1)
        from learning_games import WordGame
        self.word_game=WordGame(self.exercise['word'],True,page);layout.addWidget(self.word_game)
        if self.word_game.match:word.setText('Бұл не?')
        self.word_game.solved.connect(lambda:word.setText(self.exercise['word'].capitalize()))
        self.word_game.solved.connect(lambda:self.hero.cheer())
        from audio_ui import ListenPanel
        layout.addWidget(ListenPanel(self.app, self.exercise['word'], child=True,
                         cloud_allowed=self.exercise.get('owner_id') is None, public_sample=self.exercise.get('owner_id') is None, parent=page))
        self.stars = label('☆  ☆  ☆  ☆  ☆', 'kidStars')
        self.stars.setAccessibleName('Орындалған қайталаулар')
        layout.addWidget(self.stars)
        self.hint = label('Бірге айтып көрейік')
        layout.addWidget(self.hint)
        if not getattr(self.app, 'child_manual_mode', False):
            from speech_ui import SpeechPanel
            self.hint.hide()
            self.stars.hide();self.stars.setAccessibleName('Сөз сәйкестігі әлі бағаланбады')
            self.voice = SpeechPanel(self.app, self.exercise, child=True, parent=page)
            self.voice.recording_changed.connect(lambda active: self.hero.set_reduced(True if active else self.reduced))
            self.voice.evaluated.connect(self.voice_feedback)
            layout.addWidget(self.voice)
            self.skip_button = button('Басқа сөзді көрейік', self.continue_voice, 'kidQuiet')
            self.skip_button.hide()
            layout.addWidget(self.skip_button, 0, Qt.AlignHCenter)
            return
        self.say = button('✓  Айттым', self.repeat, 'kidPrimary')
        self.say.setMinimumWidth(360)
        layout.addWidget(self.say, 0, Qt.AlignHCenter)
        self.release_timer = QTimer(self)
        self.release_timer.setSingleShot(True)
        self.release_timer.setInterval(650)
        self.release_timer.timeout.connect(lambda: self.say.setEnabled(not self.completed))

    def voice_feedback(self, result):
        self.voice_result = result
        self.stars.show()
        self.hint.show()
        self.skip_button.setVisible(True)
        if result['status'] != 'scored':
            self.stars.setText('☆  ☆  ☆  ☆  ☆')
            self.stars.setAccessibleName('Сөз сәйкестігі бағаланбады')
            self.hint.setText('Асықпай, тағы бір рет айтып көр.')
            return
        stars = result['stars']
        self.stars.setText('  '.join(['★'] * stars + ['☆'] * (5-stars)))
        self.stars.setAccessibleName('%s / 5 сөз сәйкестігі' % stars)
        self.hero.cheer(stars == 5)
        self.skip_button.setText('Жалғастырайық →')
        self.hint.setText('Сақталды. Жарайсың!')

    def continue_voice(self):
        if self.voice_result and self.voice_result.get('status') == 'scored':
            self.completed = True
            self.finish()
        else:
            self.skip_voice()

    def skip_voice(self):
        # A recognition error must not trap the child or become a fake achievement.
        session = getattr(self.app, 'child_session', None)
        if session:
            skipped = session.setdefault('skipped', [])
            if self.exercise['id'] not in skipped:
                skipped.append(self.exercise['id'])
        self.saved = True
        self.next_exercise()

    def repeat(self):
        if self.completed or self.count >= self.exercise['repeats'] or not self.say.isEnabled():
            return
        self.count += 1
        filled = self.count * 5 // self.exercise['repeats']
        self.stars.setText('  '.join(['★'] * filled + ['☆'] * (5 - filled)))
        self.stars.setAccessibleName(f"{self.count} / {self.exercise['repeats']} қайталау")
        self.hero.cheer()
        self.say.setEnabled(False)
        if self.count == self.exercise['repeats']:
            self.completed = True
            self.finish()
        else:
            self.hint.setText('Тағы бір рет айтып көр' if self.count % 2 else 'Жарайсың! Жалғастырайық')
            self.release_timer.start()

    def finish(self):
        self.celebrating = True
        self.update()
        page, layout = self.canvas()
        layout.addWidget(label('Жарайсың!', 'kidTitle'))
        self.reward_picture = self.picture(self.exercise, page)
        self.reward_picture.joy = True
        layout.addWidget(self.reward_picture, 1)
        layout.addWidget(label('Әрекетің сақталды.' if self.voice_result else 'Сен жаттығуды аяқтадың!'))
        self.save_notice = label('')
        self.save_notice.hide()
        layout.addWidget(self.save_notice)
        self.next_button = button('Келесі ойын  →', self.next_exercise, 'kidPrimary')
        self.next_button.setMinimumWidth(360)
        layout.addWidget(self.next_button, 0, Qt.AlignHCenter)
        self.retry_button = button('Қайта сақтау', self.persist)
        self.retry_button.hide()
        layout.addWidget(self.retry_button, 0, Qt.AlignHCenter)
        self.persist()
        self.reward_picture.cheer(True)
        if not self.reduced:
            self.confetti.start()

    def persist(self):
        if self.saved or self.busy:
            return
        self.busy = True
        try:
            if not self.voice_result and self.app.db.permissions(self.app.actor, 'save_results'):
                self.app.db.save_result(self.app.actor, self.exercise['id'], self.count, True, request_id=self.request_id)
            session = getattr(self.app, 'child_session', None)
            if session and self.exercise['id'] in session['ids']:
                if self.exercise['id'] not in session['done']:
                    session['done'].append(self.exercise['id'])
                if len(session['done']) == len(session['ids']):
                    if session.get('chapter'):
                        already=self.app.db.story_progress(self.app.actor).get(session['chapter'],0)>=3
                        self.app.db.complete_child_chapter(self.app.actor, session['chapter'])
                        session['new_world_reward']=not already
                    self.next_button.setText('Сыйлығымды көру')
            self.saved = True
            self.retry_button.hide()
            self.save_notice.hide()
            self.next_button.setEnabled(True)
        except (ValueError, DatabaseError):
            self.save_notice.setText('Сақтау үшін ересектен көмек сұра.')
            self.save_notice.show()
            self.retry_button.show()
            self.next_button.setEnabled(False)
        finally:
            self.busy = False

    def next_exercise(self):
        if not self.saved:
            return
        session = getattr(self.app, 'child_session', None)
        if session:
            remaining = [i for i in session['ids'] if i not in session['done'] and i not in session.get('skipped', [])]
            item = next((e for e in self.exercises if remaining and e['id'] == remaining[0]), None)
            if item:
                self.app.show_page('practice', item)
                return
        self.session_end()

    def session_end(self):
        self.celebrating = True
        self.update()
        page, layout = self.canvas()
        session=getattr(self.app,'child_session',None) or {}
        from world_rewards import REWARDS,reward_picture
        chapter=session.get('chapter')
        earned=chapter in REWARDS and self.app.db.story_progress(self.app.actor).get(chapter,0)>=3
        layout.addWidget(label('Әлеміңе жаңа сыйлық!' if earned and session.get('new_world_reward') else 'Керемет еңбектендің!', 'kidTitle'))
        prize=reward_picture(chapter,page,220) if earned else self.picture({'word':'Сыйлық','emoji':'🏆'},page)
        from lesson_stage import LessonStage
        reward_stage=LessonStage(page);reward_stage.row.addWidget(prize);layout.addWidget(reward_stage,1)
        total=len(session.get('done',[]))
        layout.addWidget(label(REWARDS[chapter][2] if earned else '%s сөзді жаттықтырдың!' % total))
        layout.addWidget(StepDots(max(1,len(session.get('ids',[]))),total,True))
        layout.addWidget(label('Сыйлығың картада сақталады.' if earned else 'Енді біраз демалайық.'))
        layout.addWidget(button('Әлемімді көрейік →' if earned else '⌂  Демалайық', lambda: self.app.show_page('home'), 'kidPrimary'), 0, Qt.AlignHCenter)
        layout.addWidget(button('Тағы ойнаймын', self.begin, 'kidQuiet'), 0, Qt.AlignHCenter)
        if not self.reduced:
            self.confetti.start()

    def collection(self):
        page, layout = self.canvas()
        from visual_components import SceneBanner
        layout.addWidget(SceneBanner('Менің жұлдыздарым','Әр жаттығу — алға бір қадам.',True,110,'МЕНІҢ САЯХАТЫМ'))
        rows = self.app.db.results_for(self.app.actor, self.app.actor['id']) if self.app.db.permissions(self.app.actor, 'save_results') else []
        completed = list(dict.fromkeys(r['exercise_id'] for r in rows if r['finished']))[:6]
        if self.app.db.permissions(self.app.actor, 'save_results'):
            speech = self.app.db.speech_for(self.app.actor, self.app.actor['id'])
            completed = list(dict.fromkeys([r['exercise_id'] for r in speech if r['stars'] == 5] + completed))[:6]
        if not completed:
            layout.addWidget(self.picture({'word': '__guide__', 'emoji': '🐰'}, page), 1)
            layout.addWidget(label('Алғашқы жұлдызыңды жинайық!'))
        else:
            grid=CardGrid(3)
            for exercise_id in completed:
                exercise=next((e for e in self.exercises if e['id']==exercise_id),None)
                if not exercise:continue
                tile,body=surface(tone='softCard');body.addWidget(self.picture(exercise,tile,height=120))
                body.addWidget(label(exercise['word'].capitalize(),'kidTileWord'));body.addWidget(label('Жаттығылды','kidJourney'));grid.add(tile)
            layout.addWidget(grid,1)
        layout.addWidget(button('▶  Ойнайық!', self.begin, 'kidPrimary'), 0, Qt.AlignHCenter)

    def adult_info(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Ересекке арналған ақпарат')
        dialog.setMinimumWidth(520)
        from design_system import dialog_header
        layout = dialog_header(dialog,'Балаға көмектесу','Жаттығудың ыңғайлы тәсілін таңдаңыз.','sprout')
        info = QLabel('Дауыс режимінде жұлдыздар танылған сөздің сәйкестігін көрсетеді.\n'
                      'Бұл жеке дыбыстардың айтылуын бағалау емес.\n'
                      'Жазба компьютерде өңделіп, кейін жойылады.\n'
                      'Дауыссыз режимде жұлдыздар қайталау үшін беріледі.\n'
                      'Сөзді балаға айтып көрсетіп, бірге қайталаңыз.\n\n'
                      'Толық нәтижелер ересек кабинетінде сақталады.')
        from ui_help import help_hint
        layout.addWidget(help_hint(info.text(),'Дауыс пен жұлдыздар туралы'))
        info.deleteLater()
        motion = QCheckBox('Қимылды азайту')
        motion.setChecked(self.reduced)
        def toggle(value):
            self.set_motion(value)
        motion.toggled.connect(toggle)
        layout.addWidget(motion)
        manual_mode = getattr(self.app, 'child_manual_mode', False)
        def switch_mode():
            if not self.app.confirm_parent_access():
                return
            self.app.child_manual_mode = not manual_mode
            dialog.accept()
            self.app.refresh()
        layout.addWidget(button('Микрофонмен жаттығу' if manual_mode else 'Дауыссыз қайталау', switch_mode))
        if self.app.actor.get('_parent_session'):
            def parent_view():
                dialog.accept()
                self.app.return_to_adult()
            layout.addWidget(button('Ересек кабинетіне оралу', parent_view))
        layout.addWidget(button('Балаға оралу', dialog.accept, 'primary'))
        def logout():
            dialog.accept()
            self.app.logout()
        layout.addWidget(button('Аккаунттан шығу', logout))
        dialog.exec()

    def resizeEvent(self, event):
        if hasattr(self, 'confetti'):
            self.confetti.setGeometry(self.rect())
        super().resizeEvent(event)


def build(app, page, arg=None):
    return ChildWorld(app, page, arg)
