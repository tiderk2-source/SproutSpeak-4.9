from PySide6.QtWidgets import QWidget,QVBoxLayout,QPushButton,QLineEdit,QFormLayout,QComboBox,QCheckBox
import cloud_services
from db import DatabaseError
from assistant_panel import AssistantDialog, TutorJob, HELP, label, service_state
from ui_help import help_hint
from PySide6.QtCore import QThread,Signal


class LocalReadiness(QThread):
    result=Signal(str)
    def __init__(self,model,parent):
        super().__init__(parent);self.model=model
    def run(self):
        from local_ai import readiness
        self.result.emit(readiness(self.model))


class ServiceSettings(QWidget):
    def __init__(self,app):
        super().__init__(); self.app=app
        body=QVBoxLayout(self)
        body.addWidget(help_hint('Дайын көмек мәтіні интернетсіз ашылады. Қазақша онлайн дауыс API кілтінсіз қолжетімді. Еркін сұхбат жергілікті Ollama моделімен немесе OpenAI API арқылы жұмыс істейді. Azure Speech — қосымша дауыс провайдері.','Қызметтер қалай жұмыс істейді?'))
        self.status=label(''); body.addWidget(self.status)
        state=service_state()
        self.status.setText(state['error'] or ('AI: '+('осы компьютерде' if state.get('local') else 'дайын' if state['ai'] else 'бапталмаған')+' · Қазақша дауыс: онлайн'))
        self.check_local=QPushButton('Жергілікті AI-ды тексеру');body.addWidget(self.check_local)
        self.check_local.clicked.connect(self.verify_local);self.check_job=None
        actor=app.db.current(app.actor)
        if actor['role'] not in ('admin','superadmin'):
            body.addWidget(label('AI қызметін әкімші баптайды.'))
            body.addStretch(); return
        try: settings=cloud_services.configuration()
        except ValueError: settings={}
        form=QFormLayout(); self.fields={}
        self.provider=QComboBox();self.provider.addItem('Осы компьютерде · Ollama','local');self.provider.addItem('OpenAI · API','openai')
        self.provider.setCurrentIndex(0 if settings.get('provider')=='local' else 1);form.addRow('AI қызметі',self.provider)
        for key,title in [('local_model','Жергілікті модель'),('model','OpenAI модель атауы'),('openai_key','OpenAI API кілті'),('region','Azure Speech аймағы'),('azure_key','Azure Speech кілті')]:
            edit=QLineEdit(); edit.setAccessibleName(title); edit.setMaxLength(500)
            if key.endswith('_key'):
                edit.setEchoMode(QLineEdit.Password)
                edit.setPlaceholderText('Сақталған кілтті сақтау үшін бос қалдырыңыз' if settings.get('has_'+key) else 'Қызмет кілтін енгізіңіз')
            else: edit.setText(settings.get(key,''))
            self.fields[key]=edit; form.addRow(title,edit)
        self.fields['local_model'].setText(settings.get('local_model','qwen3.5:4b'))
        self.fields['model'].setPlaceholderText('Аккаунтыңызға қолжетімді модель атауы')
        self.fields['region'].setPlaceholderText('Мысалы: westeurope')
        self.voice=QComboBox(); self.voice.addItems(['kk-KZ-AigulNeural','kk-KZ-DauletNeural'])
        self.voice.setCurrentText(settings.get('voice','kk-KZ-AigulNeural')); form.addRow('Azure дауысы',self.voice)
        body.addLayout(form)
        self.clear_ai=QCheckBox('Сақталған AI кілтін жою'); self.clear_voice=QCheckBox('Сақталған дауыс кілтін жою')
        body.addWidget(self.clear_ai); body.addWidget(self.clear_voice)
        save=QPushButton('Қызмет баптауын сақтау'); save.clicked.connect(self.save); body.addWidget(save)
        body.addWidget(help_hint('Кілттер осы Windows пайдаланушысына байланыстырылып қорғалады. Сақтау сыртқы сұрау жібермейді. API қызметін пайдалану провайдер тарифіне сай төленуі мүмкін. Көп пайдаланушыға тарату үшін кілттерді серверде сақтау керек.','Кілттер және төлем'))
        body.addStretch()

    def verify_local(self):
        if self.check_job and self.check_job.isRunning():return
        try:settings=cloud_services.configuration()
        except ValueError:settings={}
        model=self.fields['local_model'].text().strip() if hasattr(self,'fields') else settings.get('local_model','qwen3.5:4b')
        if not model:
            self.status.setText('Алдымен жергілікті модель атауын енгізіңіз.');return
        self.check_local.setEnabled(False);self.status.setText('Осы компьютердегі AI тексеріліп жатыр…')
        self.check_job=LocalReadiness(model,self.app)
        self.check_job.result.connect(self.checked_local)
        self.check_job.finished.connect(self.check_job.deleteLater)
        self.check_job.start()

    def checked_local(self,message):
        self.status.setText(message);self.check_local.setEnabled(True);self.check_job=None

    def save(self):
        values={key:edit.text() for key,edit in self.fields.items()}
        values.update(provider=self.provider.currentData(),voice=self.voice.currentText(),clear_openai_key=self.clear_ai.isChecked(),clear_azure_key=self.clear_voice.isChecked())
        try:
            cloud_services.save_configuration(self.app.db,self.app.actor,values)
            self.fields['openai_key'].clear(); self.fields['azure_key'].clear()
            self.clear_ai.setChecked(False); self.clear_voice.setChecked(False)
            self.status.setText('Сақталды. AI сұхбатында тексеріңіз.')
        except (ValueError,DatabaseError,OSError) as error:
            self.status.setText(str(error) if isinstance(error,ValueError) else 'Баптау сақталмады.')
