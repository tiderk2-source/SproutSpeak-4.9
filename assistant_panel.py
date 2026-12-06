import html
"""Context help and explicit, cancellable adult AI conversations."""
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSize
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (QWidget,QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QLineEdit,QTextEdit,QCheckBox,QTabWidget,QScrollArea,QGridLayout,QProgressBar,QBoxLayout)
import cloud_services
from db import DatabaseError
from audio_ui import ListenPanel, sample_path
from speech_engine import model_ready
from ui_help import help_hint, InfoButton


HELP = {
    'Қалай жаттығамын?': 'Алдымен үлгіні тыңдаңыз. Содан кейін микрофонды қосып, сөзді айтыңыз. Өңдеу аяқталғанда нәтиже сақталады.',
    'Микрофон істемейді': 'Windows параметрлерінде микрофонға рұқсат берілгенін тексеріңіз. Қосымшаның «Баптаулар» бөлімінде микрофонды тексеруге болады.',
    'Нәтиже нені білдіреді?': 'Жұлдыздар танылған мәтіннің берілген сөзге сәйкестігін көрсетеді. Бұл жеке дыбыстың айтылу бағасы немесе диагноз емес.',
    'Хат келмеді': 'Кіріс және спам қалтасын тексеріңіз. Код 10 минутқа жарамды. Қайта сұрауға 60 секундтан кейін болады. SMTP қызметін әкімші баптайды.',
    'Дыбыс үлгісі жоқ': 'Үлгіні тыңдау батырмасын басыңыз. Алғаш тыңдауға интернет қажет; дайын үлгі компьютерге сақталады. Дыбыс шықпаса, дыбыс деңгейін тексеріңіз.',
    'Нәтиже сақталмады': 'Docker Desktop және PostgreSQL жұмысын тексеріңіз. Экрандағы «Нәтижені қайта сақтау» батырмасын басыңыз. Бір әрекет екі рет сақталмайды.',
}


def label(value):
    item=QLabel(value);item.setWordWrap(True);item.setTextFormat(Qt.PlainText);return item


def service_state():
    """Read only readiness flags; never expose stored credentials."""
    try:
        s=cloud_services.configuration()
        return {'ai':bool(s.get('local_model')) if s.get('provider')=='local' else bool(s.get('has_openai_key') and s.get('model')),
                'local':s.get('provider')=='local',
                'tts':True,'azure':bool(s.get('has_azure_key') and s.get('region')),'error':''}
    except ValueError as error:
        return {'ai':False,'tts':False,'error':str(error)}


class TutorJob(QThread):
    ready=Signal(str);failed=Signal(str)
    def __init__(self,question,context,history,parent):
        super().__init__(parent);self.question,self.context,self.history=question,context,history
    def run(self):
        try:
            if cloud_services.configuration().get('provider')=='local':
                from local_ai import run_cancellable
                answer=run_cancellable(self.question,self.context,self.history,self.isInterruptionRequested)
            else:
                answer=cloud_services.tutor_answer(self.question,self.context,self.history)
            if not self.isInterruptionRequested():self.ready.emit(answer)
        except Exception as error:
            if not self.isInterruptionRequested():
                self.failed.emit(str(error) if isinstance(error,ValueError) else 'Жауап алынбады. Қайта көріңіз.')


class AssistantDialog(QDialog):
    def __init__(self,app,exercise=None,story='',mode=None):
        super().__init__(app);self.app=app;self.guest=not app.actor
        self.actor=app.db.current(app.actor) if not self.guest else {'mode':mode or 'adult','role':'guest'}
        self.child=self.actor['mode']=='child';self.exercise=exercise or {};self.history=[];self.answer=''
        self.job=None;self.generation=0;self.pending='';self.closed=False;self.suggested=None
        self.services=service_state();self.setWindowTitle('SproutSpeak — Сөйлеу көмекшісі')
        self.resize(920,800);self.setMinimumSize(600,480)
        self.context={'page':app.page,'word':self.exercise.get('word',''),
                      'instruction':self.exercise.get('instruction',''),'story':story}
        if not self.child and not self.guest and app.db.permissions(self.actor,'save_results'):
            recent=app.db.speech_for(self.actor,self.actor['id'],limit=10)
            scored=[r['stars'] for r in recent if r['status']=='scored']
            self.context['progress']='Соңғы %s әрекет; мәтін сәйкестігі орташа %s/5. Бұл фонема бағасы емес.'%(len(recent),round(sum(scored)/len(scored),1) if scored else 'белгісіз')
        from assistant_visuals import AssistantHeader
        self.setObjectName('designedDialog');outer=QVBoxLayout(self);outer.setContentsMargins(20,18,20,18)
        self.help_banner=AssistantHeader(self.child,self.actor.get('reduced_motion',False),compact=not self.child)
        outer.addWidget(self.help_banner)
        self.chat_banner=AssistantHeader(False,self.actor.get('reduced_motion',False),True);outer.addWidget(self.chat_banner);self.chat_banner.hide()
        outer.setSpacing(10)
        if self.context['word'] or story:
            self.context_label=label('Қазір: '+(story+' · ' if story else '')+self.context['word'])
            self.context_label.setStyleSheet('color:#567064;font-size:15px;padding:2px 6px;background:transparent;');outer.addWidget(self.context_label)
        self.tabs=QTabWidget();self.tabs.setObjectName('assistantTabs');outer.addWidget(self.tabs,1)
        self.build_help()
        if not self.child and not self.guest:
            self.build_chat();outer.addWidget(self.composer);self.composer.hide();outer.addWidget(self.audio_controls);self.audio_controls.hide()
        self.tabs.currentChanged.connect(self.tab_changed)
        actions=QHBoxLayout()
        if self.child and not self.guest:
            settings=QPushButton('Ересекке арналған баптау');settings.clicked.connect(self.child_settings);actions.addWidget(settings)
        elif not self.guest:
            settings=QPushButton('AI және дауыс баптауы');settings.clicked.connect(self.open_settings);actions.addWidget(settings)
        actions.addStretch();close=QPushButton('Жаттығуға оралу' if self.child else 'Жабу');close.clicked.connect(self.reject);actions.addWidget(close);outer.addLayout(actions)
        self.setStyleSheet('''QDialog#designedDialog QPushButton{font-size:17px;min-height:30px;padding:7px 12px;border-radius:14px;}
            QDialog#designedDialog QLabel{font-size:17px;}
            QDialog#designedDialog QLabel#assistantReply{background:#F3EBDD;color:#35524C;border:1px solid #E8DCC6;border-radius:20px;padding:20px;font-size:21px;}
            QDialog#designedDialog QTextEdit{background:#F0F3EF;border:1px solid #DEE6E1;border-radius:20px;padding:12px;font-size:18px;}
            QDialog#designedDialog QPushButton#promptChip{background:#FFFAED;border:1px solid #DDDFCE;color:#355F72;font-size:16px;min-height:36px;}
            QDialog#designedDialog QLineEdit{font-size:18px;}
            QDialog#designedDialog QLabel#serviceState{font-size:14px;color:#65776F;}
            QDialog#designedDialog QPushButton#helpChoice{background:#FFFEFA;border:1px solid #DEE6DC;min-height:58px;padding:9px 13px;text-align:left;}
            QDialog#designedDialog QPushButton#helpChoice:hover{background:#F0F4E8;border-color:#91B196;}
            QDialog#designedDialog QPushButton#helpChoice:checked{background:#E2EEE4;border:2px solid #598178;color:#214F55;}
            QTabWidget#assistantTabs::pane{border:0;}
        '''+('QDialog#designedDialog QPushButton#helpChoice{font-size:22px;min-height:70px;background:#FFFDF5;color:#654397;} QDialog#designedDialog QPushButton#helpChoice:checked{background:#EFE5FA;border:2px solid #9675C3;} QDialog#designedDialog QLabel#assistantReply{background:#F1E8FB;color:#594277;border-color:#DFD1EF;}' if self.child else ''))
        if hasattr(self,'composer') and self.services['ai']:
            self.tabs.setCurrentIndex(1)

    def build_help(self):
        scroll=QScrollArea();scroll.setWidgetResizable(True);page=QWidget();body=QVBoxLayout(page);body.setSpacing(12)
        intro=label('Маған не айтамыз?' if self.child else 'Қай жерден көмектесейін?');intro.setStyleSheet('font-size:22px;font-weight:700;color:#355850;padding:3px 0;')
        heading=QHBoxLayout();heading.addWidget(intro,1);body.addLayout(heading)
        if not self.child:
            heading.addWidget(InfoButton('Дайын жауаптардың мәтіні интернетсіз ашылады. Алғаш дыбыстауға интернет керек. AI сұхбат бөлек бөлімде.','Дайын көмек туралы'))
        word=self.context['word']
        tips=({'Тапсырманы түсіндір':('«'+word+'» сөзін тыңда. Содан кейін өзің айтып көр.' if word else 'Картадан бір мекенді таңда. Суретке қарап, сөздерді бірге айтайық.'),
               'Қайта көрейік':'Асықпа. Үлгіні тағы тыңдап, сөзді қайта айтып көр. Қажет болса, ересектен көмек сұра.',
               'Микрофонға көмек':'Микрофон батырмасын бас. Сөзді айт та, тоқтат. Дауыс естілмесе, ересектен көмек сұра.'} if self.child else HELP)
        from assistant_visuals import help_icon
        choices=QGridLayout();choices.setSpacing(10);self.help_choices=[]
        self.choice_grid=choices;self.choice_buttons=[];self.choice_columns=2
        symbols=['▶','mic','✓','▦','speaker','⌂'] if not self.child else ['▶','✓','mic']
        for i,(title,answer) in enumerate(tips.items()):
            b=QPushButton(title);b.setObjectName('helpChoice');b.setCheckable(True);b.setIcon(help_icon(symbols[i],self.child));b.setIconSize(QSize(48,48));self.help_choices.append(b)
            b.clicked.connect(lambda checked=False,a=answer,choice=b:self.select_help(choice,a));choices.addWidget(b,i//2,i%2)
            self.choice_buttons.append(b)
        if self.child and word and not self.guest:
            b=QPushButton('Үлгіні тыңдайық');b.setObjectName('helpChoice');b.setIcon(help_icon('speaker',True));b.setIconSize(QSize(48,48));b.clicked.connect(self.listen_sample);choices.addWidget(b,1,1)
            self.choice_buttons.append(b)
        if self.child:
            from assistant_visuals import ListeningCorner
            self.listening_corner=ListeningCorner(page);choice_row=QHBoxLayout();choice_row.setSpacing(14)
            choice_row.addWidget(self.listening_corner);choice_row.addLayout(choices,1);body.addLayout(choice_row)
        else:body.addLayout(choices)
        self.help_answer=label('Көмек түрін таңда.' if self.child else 'Сұрағыңызды таңдаңыз.');self.help_answer.setObjectName('assistantReply');body.addWidget(self.help_answer)
        if not self.guest:
            self.help_listen=ListenPanel(self.app,'',self.child,False,parent=page)
            self.help_listen.listen.setText('Көмекті тыңдау');self.help_listen.hide();body.addWidget(self.help_listen)
            if word:
                self.sample=ListenPanel(self.app,word,self.child,self.exercise.get('owner_id') is None,parent=page,public_sample=self.exercise.get('owner_id') is None)
                if self.child:self.sample.listen.setText('Сөзді тыңдау')
                self.sample.hide();body.addWidget(self.sample)
            self.help_listen.listen.setToolTip('Дайын көмек мәтіні қазақша дыбысталады. Алғаш тыңдауға интернет керек.')
        else:body.addWidget(label('Жаттығу мен дауыс — аккаунтпен кірген соң.'))
        if not self.child and not self.guest and self.app.db.permissions(self.actor,'save_results'):
            b=QPushButton('Келесі жаттығуды ұсын');b.clicked.connect(self.suggest);body.addWidget(b)
            self.open_suggestion=QPushButton('Ұсынылған жаттығуды ашу');self.open_suggestion.clicked.connect(self.open_next);self.open_suggestion.hide();body.addWidget(self.open_suggestion)
        body.addStretch();scroll.setWidget(page);self.help_scroll=scroll;self.tabs.addTab(scroll,'Дайын көмек')

    def select_help(self,choice,answer):
        for button in self.help_choices:button.setChecked(button is choice)
        self.show_help(answer)

    def show_help(self,answer):
        self.help_answer.setText(answer)
        if hasattr(self,'help_listen'):
            self.help_listen.set_text(answer)
            self.help_listen.cloud_allowed=not (self.child and self.context['word'] and self.exercise.get('owner_id') is not None)
            self.help_listen.public_sample=self.help_listen.cloud_allowed
            self.help_listen.show()
            if hasattr(self,'sample'):self.sample.hide()
            QTimer.singleShot(0,self,lambda:self.help_scroll.ensureWidgetVisible(self.help_listen.listen,8,12))

    def listen_sample(self):
        if hasattr(self,'help_listen'):self.help_listen.hide()
        self.help_answer.setText('Үлгіні тыңда. Содан кейін жаттығуға оралып, өзің айтып көр.')
        if hasattr(self,'sample'):self.sample.show();self.sample.start()

    def build_chat(self):
        cloud=QWidget();box=QVBoxLayout(cloud);box.setSpacing(8)
        self.info_toggle=QPushButton('Қызметтер және келісім');self.info_toggle.setCheckable(True)
        self.info_toggle.setAccessibleDescription('Қызмет күйін және деректерді жіберу келісімін ашу')
        self.new_chat=QPushButton('Жаңа әңгіме');self.new_chat.setToolTip('Осы терезедегі әңгіме мен дыбысты тазалау');self.new_chat.clicked.connect(self.clear_conversation)
        self.info_toggle.setChecked(not self.services.get('local') and not self.actor.get('cloud_ai_consent',False))
        self.info_panel=QWidget();info=QVBoxLayout(self.info_panel);info.setContentsMargins(0,0,0,0);info.setSpacing(5)
        box.addWidget(self.info_panel);self.info_panel.setVisible(self.info_toggle.isChecked());self.info_toggle.toggled.connect(self.info_panel.setVisible)
        self.readiness=label('');self.readiness.setObjectName('serviceState');info.addWidget(self.readiness)
        self.consent=QCheckBox('AI қолдануға келісемін')
        self.consent.setAccessibleDescription('Сұрақ, тапсырма мәтіні және қысқа оқу қорытындысы сыртқы AI қызметіне жіберіледі.')
        self.consent.setChecked(self.actor.get('cloud_ai_consent',False));self.consent.toggled.connect(self.consent_changed);info.addWidget(self.consent)
        note=label('Сұхбат осы компьютерде өңделеді. «Тыңдау» жауап мәтінін Microsoft дауыс қызметіне жібереді.' if self.services.get('local') else 'Сұрақ пен оқу контексі AI сервисіне жіберіледі. «Тыңдау» жауап мәтінін Microsoft дауыс қызметіне жібереді.');note.setObjectName('serviceState');info.addWidget(note)
        info.addWidget(help_hint('Микрофон жазбасы осы компьютерде мәтінге айналады. AI-ға тек өзіңіз «Жіберу» басқан мәтін, тапсырма және қысқа оқу қорытындысы жіберіледі. Жауап аудиосы уақытша сақталады. AI қателесуі мүмкін.','Деректер және келісім'))
        prompts=QHBoxLayout();self.prompt_layout=prompts
        for title,question in [('Түсіндір','Осы тапсырманы қарапайым тілмен түсіндір.'),('Мысал келтір','Осы сөзбен қысқа сөйлем құрастыр.'),('Диалог құрайық','Осы жағдаят бойынша қысқа диалог бастайық. Бір сұрақтан қой.')]:
            b=QPushButton(title);b.setObjectName('promptChip');b.clicked.connect(lambda checked=False,q=question:self.prepare_question(q));prompts.addWidget(b)
        prompts.addWidget(self.info_toggle);box.addLayout(prompts)
        reset_row=QHBoxLayout();reset_row.addStretch();reset_row.addWidget(self.new_chat);box.addLayout(reset_row)
        self.transcript=QTextEdit();self.transcript.setReadOnly(True);self.transcript.setMinimumHeight(130);self.transcript.setAccessibleName('Көмекшімен әңгіме')
        self.transcript.setPlaceholderText('Мысалы: «Кафеде тапсырыс беруді үйрет».');self.transcript.setToolTip('Әңгіме осы терезеде ғана сақталады.');box.addWidget(self.transcript,1)
        self.composer=QWidget();compose=QVBoxLayout(self.composer);compose.setContentsMargins(0,0,0,0);compose.setSpacing(6)
        self.input=QLineEdit();self.input.setMaxLength(1500);self.input.setPlaceholderText('Сұрағыңызды жазыңыз немесе дауыспен енгізіңіз');self.input.setAccessibleName('Көмекшіге сұрақ');self.input.returnPressed.connect(self.send);compose.addWidget(self.input)
        row=QHBoxLayout();self.voice_toggle=QPushButton('Микрофон');self.voice_toggle.setCheckable(True);row.addWidget(self.voice_toggle)
        self.send_button=QPushButton('Жіберу');self.send_button.setObjectName('primary');self.send_button.clicked.connect(self.send);row.addWidget(self.send_button,1)
        self.cancel_button=QPushButton('Тоқтату');self.cancel_button.clicked.connect(self.cancel);self.cancel_button.setEnabled(False);row.addWidget(self.cancel_button);compose.addLayout(row)
        self.voice_area=QScrollArea();self.voice_area.setWidgetResizable(True);self.voice_area.setMaximumHeight(220)
        from speech_ui import SpeechPanel
        self.voice=SpeechPanel(self.app,{'word':'','kind':'phrase'},parent=cloud,conversation=True);self.voice.evaluated.connect(self.voice_received)
        self.voice_area.setWidget(self.voice);self.voice_area.hide();self.voice_toggle.toggled.connect(self.voice_area.setVisible);compose.addWidget(self.voice_area)
        self.voice.recording_changed.connect(lambda active:self.send_button.setEnabled(not active and not self.job and self.services['ai']))
        self.busy=QProgressBar();self.busy.setRange(0,0);self.busy.setFixedHeight(5);self.busy.hide();compose.addWidget(self.busy)
        self.status=label('');self.status.setObjectName('serviceState');compose.addWidget(self.status)
        self.audio_controls=QWidget();audio_box=QVBoxLayout(self.audio_controls);audio_box.setContentsMargins(0,0,0,0);audio_box.setSpacing(3)
        self.listen=ListenPanel(self.app,'',cloud_allowed=False,parent=self.audio_controls,require_consent=True,online_reply=True)
        self.listen.listen.setToolTip('Жауап мәтіні қазақша дыбыстау үшін Microsoft қызметіне жіберіледі.')
        self.listen.listen.setText('Жауапты тыңдау');self.listen.hide();audio_box.addWidget(self.listen)
        self.listen.listen.clicked.connect(self.reveal_voice_consent)
        self.listen.listen.setObjectName('replyPlayback')
        self.listen.listen.setStyleSheet('QPushButton{background:#E5EEE3;color:#2F6056;border:1px solid #C6D9C8;font-weight:700;} QPushButton:hover{background:#D6E6D2;}')
        self.listen.slow.setMaximumWidth(125);self.listen.stop_button.setMaximumWidth(125)
        self.autoread=QCheckBox('Жауапты автоматты оқу');self.autoread.setToolTip('Осы сеансқа арналған таңдау. Жауап мәтіні дауыс қызметіне жіберіледі.')
        self.autoread.setChecked(getattr(self.app,'_assistant_auto_read',{}).get(self.actor['id'],False));self.autoread.toggled.connect(self.auto_changed);audio_box.addWidget(self.autoread)
        self.chat_scroll=QScrollArea();self.chat_scroll.setWidgetResizable(True);self.chat_scroll.setWidget(cloud)
        self.tabs.addTab(self.chat_scroll,'AI сұхбат');self.refresh_services()

    def refresh_services(self):
        self.services=service_state()
        self.readiness.setText('AI: '+('осы компьютерде' if self.services.get('local') else 'дайын' if self.services['ai'] else 'бапталмаған')+' · Дауыс: онлайн · Микрофон: '+('дайын' if model_ready() else 'модель қажет'))
        self.status.setText(self.services['error'] or ('' if self.services['ai'] else 'AI бапталмаған: модель немесе API кілті қажет.'))
        if self.services.get('local'):
            self.consent.setText('Жауапты онлайн дыбыстауға келісемін')
            self.consent.setAccessibleDescription('Мәтіндік сұхбат компьютерде қалады. Жауапты тыңдау мәтінді Microsoft дауыс қызметіне жібереді.')
            self.consent.setToolTip('Еркін мәтіндік сұхбат компьютерде өңделеді. Тыңдау үшін жауап мәтіні Microsoft дауыс қызметіне жіберіледі.')
        self.send_button.setEnabled(self.services['ai'] and not self.job)

    def resizeEvent(self,event):
        if hasattr(self,'listening_corner'):self.listening_corner.setVisible(self.width()>=860)
        if hasattr(self,'choice_grid'):
            columns=1 if self.width()<800 else 2
            if columns!=self.choice_columns:
                self.choice_columns=columns
                for b in self.choice_buttons:self.choice_grid.removeWidget(b)
                for i,b in enumerate(self.choice_buttons):self.choice_grid.addWidget(b,i//columns,i%columns)
        if hasattr(self,'prompt_layout'):
            self.prompt_layout.setDirection(QBoxLayout.TopToBottom if self.width()<760 else QBoxLayout.LeftToRight)
        super().resizeEvent(event)

    def prepare_question(self,question):
        self.input.setText(question);self.input.setFocus()

    def voice_received(self,result):
        if result.get('status')!='transcribed':
            self.status.setText('Сұрақ анық танылмады. Қайта айтыңыз немесе мәтінмен жазыңыз.');return
        text=result.get('transcript','').strip()
        if text:
            self.input.setText(text[:1500]);self.status.setText('Мәтінді тексеріп, «Жіберу» басыңыз.')

    def reveal_voice_consent(self):
        if not self.consent.isChecked():
            self.info_toggle.setChecked(True)
            self.consent.setFocus()
            QTimer.singleShot(0,self,lambda:self.chat_scroll.ensureWidgetVisible(self.consent))

    def auto_changed(self,enabled):
        preferences=getattr(self.app,'_assistant_auto_read',{});preferences[self.actor['id']]=enabled;self.app._assistant_auto_read=preferences
        if not enabled:self.listen.stop()

    def consent_changed(self,enabled):
        try:self.actor=self.app.db.set_cloud_consent(self.actor,enabled)
        except (ValueError,DatabaseError):
            self.consent.blockSignals(True);self.consent.setChecked(not enabled);self.consent.blockSignals(False);self.status.setText('Келісімді сақтау мүмкін болмады.');return
        if not enabled:
            if not self.services.get('local'):self.cancel()
            self.listen.cloud_allowed=False;self.listen.hide()
        elif hasattr(self,'info_toggle'):
            self.info_toggle.setChecked(False)

    def send(self):
        if self.child or self.guest or self.closed or (self.job and self.job.isRunning()):return
        try:
            self.actor=self.app.db.current(self.actor)
            self.services=service_state()
            if self.actor['mode']=='child':raise ValueError('Бұл сұхбат ересектерге арналған.')
            if not self.services.get('local') and not self.actor.get('cloud_ai_consent'):raise ValueError('Алдымен AI қызметіне деректер жіберуге келісім беріңіз.')
            question=self.input.text().strip()
            if not question:raise ValueError('Сұрағыңызды жазыңыз.')
            self.services=service_state()
            if not self.services['ai']:raise ValueError('AI бапталмаған. «AI және дауыс баптауы» бөлімін ашыңыз.')
        except (ValueError,DatabaseError) as error:
            self.status.setText(str(error) if isinstance(error,ValueError) else 'Аккаунт тексерілмеді.');return
        self.voice.cancel_job();self.voice_toggle.setChecked(False);self.app.stop_audio();self.listen.hide()
        self.pending=question;self.input.clear();self.send_button.setEnabled(False);self.voice_toggle.setEnabled(False)
        self.cancel_button.setEnabled(True);self.busy.show();self.status.setText('Жауап дайындалуда…')
        self.render_history(pending=question);self.generation+=1;token=self.generation
        job=TutorJob(question,dict(self.context),list(self.history),self.app);self.job=job
        job.ready.connect(lambda answer:self.deliver(token,answer));job.failed.connect(lambda message:self.failed(message) if token==self.generation else None)
        def finished():
            if self.job is job:
                self.job=None;self.busy.hide();self.cancel_button.setEnabled(False);self.voice_toggle.setEnabled(True)
                self.send_button.setEnabled(self.services['ai'])
        job.finished.connect(finished);job.finished.connect(job.deleteLater);job.start()

    def render_history(self,pending=''):
        rows=list(self.history)+([{'role':'user','content':pending}] if pending else [])
        bubbles=[]
        for r in rows:
            user=r['role']=='user';name='Сіз' if user else 'SproutSpeak · Көмекші'
            color='#E5EFEB' if user else '#FFFEF8'
            content=html.escape(str(r['content'])).replace('\n','<br>')
            bubbles.append('<table width="100%" cellspacing="0" cellpadding="13" bgcolor="'+color+'"><tr><td><span style="font-size:12px;color:#618176">'+name+'</span><br><span style="color:#284B49;font-size:18px">'+content+'</span></td></tr></table><br>')
        self.transcript.setHtml(''.join(bubbles))
        self.transcript.moveCursor(QTextCursor.End);self.transcript.ensureCursorVisible()
        QTimer.singleShot(0,self.scroll_to_reply)

    def scroll_to_reply(self):
        if self.closed:return
        bar=self.transcript.verticalScrollBar();bar.setValue(bar.maximum())

    def deliver(self,token,answer):
        if token==self.generation:self.received(answer)

    def received(self,answer):
        if self.closed or not self.isVisible():return
        if not self.services.get('local') and not self.consent.isChecked():return
        try:
            current=self.app.db.current(self.actor)
            if current.get('mode')=='child' or not self.app.actor or current['id']!=self.app.actor.get('id'):return
            if not self.services.get('local') and not current.get('cloud_ai_consent'):return
        except (ValueError,DatabaseError):return
        self.history.extend([{'role':'user','content':self.pending},{'role':'assistant','content':answer}]);self.history=self.history[-12:]
        self.answer=answer;self.render_history();self.status.setText('Жауап дайын.');self.listen.set_text(answer);self.listen.cloud_allowed=True;self.listen.show()
        if self.autoread.isChecked() and self.tabs.currentIndex()==1 and self.services['tts']:self.listen.start()
        elif self.autoread.isChecked() and not self.services['tts']:self.status.setText('Жауап дайын. Автоматты оқу үшін дауыс қызметін баптау қажет.')

    def failed(self,message):
        if not self.closed:
            self.status.setText(message)
            if not self.input.text():self.input.setText(self.pending)
            self.render_history()

    def clear_conversation(self):
        if self.history or self.pending or self.input.text():
            from design_system import ask
            if not ask(self,'Жаңа әңгіме','Осы терезедегі әңгіме тазартылады.','Жаңадан бастау'):return
        self.cancel();self.voice.cancel_job();self.voice_toggle.setChecked(False)
        self.history=[];self.pending='';self.answer='';self.input.clear()
        self.listen.set_text('');self.listen.hide();self.status.setText('');self.render_history();self.input.setFocus()

    def cancel(self):
        self.generation+=1
        if self.job and self.job.isRunning():
            self.job.requestInterruption()
            if not self.input.text():self.input.setText(self.pending)
        if hasattr(self,'listen'):self.listen.stop()
        if hasattr(self,'status'):self.status.setText('Тоқтатылды.');self.busy.hide();self.cancel_button.setEnabled(False);self.render_history()

    def tab_changed(self,index):
        self.help_banner.setVisible(index==0);self.chat_banner.setVisible(index==1)
        if hasattr(self,'audio_controls'):self.audio_controls.setVisible(index==1);self.composer.setVisible(index==1)
        for panel in self.findChildren(ListenPanel):panel.stop()
        if hasattr(self,'voice'):self.voice.cancel_job();self.voice_toggle.setChecked(False)

    def suggest(self):
        try:
            self.help_listen.stop();self.help_listen.hide()
            from learning_analytics import load_profile_history,analyze_profile
            rec=analyze_profile(load_profile_history(self.app.db,self.actor))['recommendation']
            self.suggested=next((e for e in self.app.db.visible_exercises(self.actor) if e['id']==rec['exercise_id']),None)
            self.help_answer.setText(rec['title']+'\n'+rec['explanation']+'\nБұл — оқу тарихына негізделген ережелік ұсыным.')
            self.open_suggestion.setVisible(self.suggested is not None)
        except (ValueError,DatabaseError):self.help_answer.setText('Ұсынымды есептеу мүмкін болмады. Қосылымды тексеріңіз.')

    def open_next(self):
        if self.suggested:self.accept();self.app.show_page('practice',self.suggested)

    def open_settings(self):
        self.accept();self.app.show_page('profile','services')

    def child_settings(self):
        from child_ui import ChildWorld
        world=self.app.findChild(ChildWorld);self.accept()
        if world:QTimer.singleShot(0,world.adult_info)

    def done(self,result):
        self.closed=True;self.cancel()
        if hasattr(self,'voice'):self.voice.cancel_job()
        for panel in self.findChildren(ListenPanel):panel.stop();panel.clean_temporary()
        super().done(result)
