"""A complete read-only tour; no actor, microphone or progress writes."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QScrollArea,QComboBox,QLineEdit
from screens import label,button,grid_clear,line
from theme import stylesheet
from learning_content import STORIES,CHILD_CHAPTERS
from design_system import card,empty_state
from experience import ScenePoster
from web_journey import WebJourneyBoard as JourneyBoard
from journey_widgets import AdaptivePair

class GuestPreview(QWidget):
    def __init__(self,app):
        super().__init__();self.app=app;self.mode='adult';self.offset=0;self.reduced=False;self.setObjectName('guestTour')
        self.rows=app.db.preview_exercises(self.mode)
        root=QVBoxLayout(self);root.setContentsMargins(24,14,24,14);root.setSpacing(8)
        header=QHBoxLayout();header.addWidget(label('SproutSpeak','brand'));header.addStretch()
        help_button=button('Көмек',app.open_assistant);help_button.setMaximumWidth(90);header.addWidget(help_button)
        self.mode_picker=QComboBox();self.mode_picker.setAccessibleName('Қонақтың қарау режимі')
        self.mode_picker.addItem('Ересектерге','adult');self.mode_picker.addItem('Балаларға','child');self.mode_picker.setMaximumWidth(180)
        self.mode_picker.currentIndexChanged.connect(self.switch_mode);header.addWidget(self.mode_picker)
        for title,route in [('Кіру','login'),('Тіркелу','register')]:
            b=button(title,lambda r=route:app.show_auth(r),route=='register');b.setMaximumWidth(140);header.addWidget(b)
        root.addLayout(header)
        navigation=QHBoxLayout();self.nav=[]
        for title,callback in [('Саяхат',self.home),('Жаттығулар',self.catalog),('Нәтижелер',self.results)]:
            b=button(title,callback);b.setObjectName('tourTab');b.setCheckable(True);navigation.addWidget(b);self.nav.append(b)
        navigation.addStretch()
        motion=button('Қимылды азайту',lambda:None);motion.setCheckable(True);motion.setObjectName('tourTab');motion.toggled.connect(self.reduce_motion);navigation.addWidget(motion)
        badge=label('ТАНЫСУ РЕЖИМІ','tourBadge');badge.setToolTip('Жаттығу аккаунтпен кіргеннен кейін ашылады.');navigation.addWidget(badge)
        root.addLayout(navigation)
        self.scroll=QScrollArea();self.scroll.setWidgetResizable(True);root.addWidget(self.scroll,1)
        self.surface=QWidget();self.body=QVBoxLayout(self.surface);self.body.setContentsMargins(0,8,0,0);self.body.setSpacing(12)
        self.scroll.setWidget(self.surface);self.apply_style();self.home()

    def apply_style(self):
        self.setStyleSheet(stylesheet({'mode':self.mode,'font_size':18})+'''
            #guestTour QLabel#brand{font-size:25px;} #guestTour QPushButton{font-size:17px;padding:6px 16px;min-height:26px;border-radius:14px;}
            #guestTour QComboBox{font-size:16px;min-height:24px;padding:5px 10px;}
            #guestTour QPushButton#tourTab{background:transparent;border:0;color:#66726D;}
            #guestTour QPushButton#tourTab:checked{background:#EAE7F3;color:#685099;}
            #guestTour QPushButton#tourTab:focus{border:2px solid #7956B1;}
            #guestTour QLabel#tourBadge{font-size:12px;font-weight:700;color:#6A766C;}
            #guestTour QLabel#title{font-size:28px;} #guestTour QLabel#muted{font-size:16px;}
        '''+('QWidget#guestTour QPushButton#tourTab:checked{background:#DFEAE7;color:#355F72;} QWidget#guestTour QPushButton#tourTab:focus{border-color:#355F72;}' if self.mode=='adult' else ''))

    def switch_mode(self):
        def change():
            self.mode=self.mode_picker.currentData();self.rows=self.app.db.preview_exercises(self.mode);self.offset=0;self.apply_style();self.home()
        self.app.attempt(change)

    def reduce_motion(self,value):
        from web_journey import WebJourneyBoard as WorldMap
        self.reduced=value
        from web_catalog import WebCatalog
        for cls in (WorldMap,WebCatalog):
            for world in self.findChildren(cls):world.set_reduced(value)

    def clear(self,title,tab=0,back=False):
        grid_clear(self.body);self.scroll.verticalScrollBar().setValue(0)
        for i,b in enumerate(self.nav):b.setChecked(i==tab)
        row=QHBoxLayout()
        if back:row.addWidget(button('← Артқа',self.home))
        if title:row.addWidget(label(title,'title'),1);self.body.addLayout(row)

    def gate(self):
        tile,body=card('Жаттығулар аккаунтпен ашылады.',tone='tintCard')
        body.addLayout(line(button('Кіру',lambda:self.app.show_auth('login')),button('Тіркелу',lambda:self.app.show_auth('register'),True)));self.body.addWidget(tile)

    def home(self):
        child=self.mode=='child';self.clear('Сөздер әлемін зерттейік!' if child else 'Бүгін қай оқиғаны таңдайсыз?')

        board=JourneyBoard(CHILD_CHAPTERS if child else STORIES,child=child,preview=True,reduced=self.reduced)
        board.activated.connect(lambda i:self.chapter(*CHILD_CHAPTERS[i][1:]) if child else self.story(STORIES[i]));self.body.addWidget(board,1)

    def chapter(self,title,goal,words):
        self.clear(title,back=True);index=next(i for i,c in enumerate(CHILD_CHAPTERS) if c[1]==title)
        intro,body=card(goal,'Үш сөзден тұратын шағын ойын.','apricotCard');body.addWidget(ScenePoster(index,True))
        words_panel=QWidget();words_box=QVBoxLayout(words_panel);words_box.setContentsMargins(0,0,0,0)
        from child_ui import MovingPicture
        for word in words:
            e=next((e for e in self.rows if e['word']==word),{'word':word,'emoji':''})
            tile,inner=card();row=QHBoxLayout();pic=MovingPicture(e,True);pic.setFixedSize(80,70);row.addWidget(pic);row.addWidget(label(word.capitalize(),'sectionTitle'),1);inner.addLayout(row);words_box.addWidget(tile)
        self.body.addWidget(AdaptivePair(intro,words_panel,(5,5),800));self.gate();self.body.addStretch()

    def story(self,story):
        self.clear(story[1],back=True)
        intro,box=card('СІЗДІҢ МИССИЯҢЫЗ',story[2],'apricotCard');box.addWidget(ScenePoster(STORIES.index(story)));box.addWidget(label('Төрт реплика · өз қарқыныңызбен','muted'))
        dialogue,body=card('Әңгіме қалай басталады?');body.addWidget(label(story[4][0][0],'muted'));body.addWidget(label('«'+story[4][0][1]+'»','sceneTitle'))
        for i,(cue,phrase,letter) in enumerate(story[4][1:],2):body.addWidget(label('%s. %s'%(i,cue),'muted'))
        self.body.addWidget(AdaptivePair(intro,dialogue,(5,5),800));self.gate();self.body.addStretch()

    def catalog(self):
        from web_catalog import WebCatalog
        self.clear('',1)
        catalog=WebCatalog(self.rows,self.mode=='child',reduced=self.reduced)
        def preview(eid):
            exercise=next((e for e in self.rows if e['id']==eid),None)
            if exercise:self.exercise(exercise)
        catalog.activated.connect(preview);self.body.addWidget(catalog,1)

    def exercise(self,e):
        self.clear('Тапсырмамен танысу',1,True)
        from child_ui import MovingPicture
        tile,body=card();from visual_components import SceneBanner
        body.addWidget(SceneBanner('Тыңдау және айту','Аккаунтпен кіргенде ашылады.',self.mode=='child',130,'ЖАТТЫҒУ ҮЛГІСІ'))
        pic=MovingPicture(e,True);pic.setMinimumHeight(170);body.addWidget(pic)
        body.addWidget(label(e['word'].capitalize(),'hero',True));body.addWidget(label(e['instruction'],'muted',True))
        row=QHBoxLayout()
        for caption in ('Тыңдау','Айту'):
            b=button(caption,lambda:None);b.setEnabled(False);b.setToolTip('Жаттығу аккаунтпен кіргеннен кейін ашылады.');row.addWidget(b)
        body.addLayout(row);self.body.addWidget(tile);self.gate();self.body.addStretch()

    def results(self):
        self.clear('Нәтижелер',2)
        self.body.addWidget(empty_state('Жетістіктеріңіз осында жиналады','Жаттыққан сөздеріңіз бен аяқталған оқиғаларыңыз.','chart'));self.gate();self.body.addStretch()
