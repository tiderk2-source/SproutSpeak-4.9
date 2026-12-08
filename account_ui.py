from ui_help import help_hint
"""Account editing and explicit mail actions. SMTP work never runs on the UI thread."""
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QScrollArea, QSpinBox, QTabWidget, QVBoxLayout, QWidget,
)
from auth import PasswordEdit, Request
from db import DatabaseError


def label(value):
    item = QLabel(value); item.setWordWrap(True); item.setTextFormat(Qt.PlainText)
    return item


def field(name, value='', password=False):
    item = PasswordEdit() if password else QLineEdit()
    item.setText(value or ''); item.setAccessibleName(name)
    item.setMaxLength(128 if password else 254)
    return item


class AsyncWidget(QWidget):
    def __init__(self, app, parent=None):
        super().__init__(parent); self.app = app; self.worker = None; self.busy = False
        self.status = label(''); self.status.setAccessibleName('Әрекет нәтижесі')
        self.status.hide()

    def message(self, value, error=False):
        self.status.setText(value); self.status.setStyleSheet(
            'QLabel { color: #9F1D14; padding: 10px; }' if error else
            'QLabel { color: #25645A; padding: 10px; }')
        self.status.show()

    def run(self, callback, button, done):
        if self.busy: return
        self.busy = True; self.status.hide()
        self.pending_button, self.pending_title, self.done = button, button.text(), done
        button.setText('Күте тұрыңыз…'); self.setEnabled(False)
        self.worker = Request(callback, self.app)
        self.worker.finished.connect(self.finished)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.start()

    def finished(self):
        worker, self.worker = self.worker, None
        self.busy = False; self.setEnabled(True); self.pending_button.setText(self.pending_title)
        if worker.error:
            self.message(worker.error, True)
        else:
            self.done(worker.actor)


class ProfilePanel(AsyncWidget):
    def __init__(self, app):
        super().__init__(app)
        self.actor = app.db.account_profile(app.actor)
        layout = QVBoxLayout(self)
        layout.addWidget(label('Логин: ' + self.actor['username']))
        request_status = self.actor.get('role_request_status')
        if request_status in ('pending', 'rejected'):
            layout.addWidget(label('Логопед өтінімі: суперәкімшінің қарауында.' if request_status == 'pending'
                                   else 'Логопед өтінімі қабылданбады. Әкімшіге хабарласыңыз.'))
        form = QFormLayout()
        self.full_name = field('Аты-жөні', self.actor.get('full_name', '')); self.full_name.setMaxLength(100)
        self.email = field('Электрондық пошта', self.actor.get('email', ''))
        self.email.setPlaceholderText('name@example.com'); self.email.setInputMethodHints(Qt.ImhEmailCharactersOnly)
        form.addRow('Аты-жөні', self.full_name); form.addRow('Электрондық пошта', self.email)
        layout.addLayout(form)
        self.edit_button = QPushButton('Профильді өңдеу'); self.edit_button.setObjectName('primary')
        self.edit_button.clicked.connect(self.begin_edit); layout.addWidget(self.edit_button)
        self.save_button = QPushButton('Өзгерістерді сақтау'); self.save_button.setObjectName('primary')
        self.save_button.clicked.connect(self.save)
        self.cancel_button = QPushButton('Бас тарту'); self.cancel_button.clicked.connect(self.cancel_edit)
        actions = QHBoxLayout(); actions.addWidget(self.cancel_button); actions.addWidget(self.save_button)
        layout.addLayout(actions)
        layout.addWidget(self.status); layout.addStretch()
        self.set_editing(False)

    def set_editing(self, editing):
        self.editing = editing
        self.full_name.setReadOnly(not editing); self.email.setReadOnly(not editing)
        self.edit_button.setVisible(not editing)
        self.save_button.setVisible(editing); self.cancel_button.setVisible(editing)

    def begin_edit(self):
        if self.busy: return
        self.status.hide(); self.set_editing(True); self.full_name.setFocus()

    def cancel_edit(self):
        if self.busy: return
        self.full_name.setText(self.actor.get('full_name', ''))
        self.email.setText(self.actor.get('email') or '')
        self.status.hide(); self.set_editing(False)

    def save(self):
        if not self.editing or self.busy: return
        name, email = self.full_name.text().strip(), self.email.text().strip()
        if not name or not email: return self.message('Аты-жөні мен электрондық поштаны толтырыңыз.', True)
        self.run(lambda: self.app.db.run_isolated('update_profile', self.actor, name, email), self.save_button, self.saved)

    def saved(self, actor):
        self.actor = actor
        if self.app.actor and self.app.actor.get('id') == actor['id']:
            self.app.actor = actor
            if getattr(self.app, 'account', None) and self.app.account.get('id') == actor['id']:
                self.app.account = actor
        self.cancel_edit()
        self.message('Профиль сақталды.')


class PasswordPanel(AsyncWidget):
    def __init__(self, app):
        super().__init__(app); self.actor = dict(app.actor)
        layout = QVBoxLayout(self)
        layout.addWidget(help_hint('Қазіргі құпиясөзді растаңыз. Жаңа құпиясөз кемінде 8 таңбадан тұрады.','Құпиясөз талаптары'))
        form = QFormLayout(); self.fields = {}
        for key, title in [('current', 'Қазіргі құпиясөз'), ('new', 'Жаңа құпиясөз'), ('confirm', 'Қайта енгізіңіз')]:
            self.fields[key] = field(title, password=True); form.addRow(title, self.fields[key])
        layout.addLayout(form)
        self.save_button = QPushButton('Құпиясөзді өзгерту'); self.save_button.setObjectName('primary')
        self.save_button.clicked.connect(self.save); layout.addWidget(self.save_button)
        layout.addWidget(self.status); layout.addStretch()

    def save(self):
        current, new, confirm = (self.fields[k].text() for k in ('current', 'new', 'confirm'))
        if not current: return self.message('Қазіргі құпиясөзді енгізіңіз.', True)
        if new != confirm: return self.message('Жаңа құпиясөздер сәйкес келмейді.', True)
        self.run(lambda: self.app.db.run_isolated('change_password', self.actor, current, new), self.save_button, self.saved)

    def saved(self, actor):
        for item in self.fields.values(): item.clear()
        self.message('Құпиясөз өзгертілді. Келесі кіруде жаңа құпиясөзді қолданыңыз.')


class MailSettingsPanel(AsyncWidget):
    """Administrator settings; password stays masked and is stored by DPAPI backend."""
    def __init__(self, app):
        super().__init__(app)
        import mail_service
        self.mail_service = mail_service; self.mail_state = mail_service.mail_status()
        layout = QVBoxLayout(self)
        self.explanation = label(''); layout.addWidget(self.explanation)
        self.admin = app.actor.get('role') in ('admin', 'superadmin') and app.actor.get('mode') == 'adult'
        if self.admin:
            self.mode = QComboBox(); self.mode.setAccessibleName('Пошта режимі')
            self.mode.addItem('Brevo / Gmail / SMTP арқылы жіберу', 'smtp')
            self.mode.addItem('Жергілікті демонстрация — сыртқа жіберілмейді', 'local')
            self.mode.setCurrentIndex(max(0, self.mode.findData(self.mail_state.get('mode', 'local'))))
            layout.addWidget(self.mode)
            self.guide_button = QPushButton('Gmail-ді қадаммен қосу')
            self.guide_button.clicked.connect(self.show_gmail_help)
            layout.addWidget(self.guide_button)
            brevo_guide = QPushButton('Brevo-ны қосу нұсқаулығы')
            brevo_guide.clicked.connect(self.show_brevo_help)
            layout.addWidget(brevo_guide)
            self.smtp_area = QWidget(); form = QFormLayout(self.smtp_area)
            self.sender = field('Жіберуші пошта', self.mail_state.get('sender', ''))
            self.username = field('SMTP пайдаланушысы', self.mail_state.get('username', ''))
            self.host = field('SMTP сервері', self.mail_state.get('host') or 'smtp.gmail.com')
            self.sender.editingFinished.connect(self.fill_gmail_username)
            self.port = QSpinBox(); self.port.setRange(1, 65535); self.port.setValue(self.mail_state.get('port') or 587)
            self.port.setAccessibleName('SMTP порты')
            self.security = QComboBox(); self.security.setAccessibleName('Байланысты қорғау')
            self.security.addItem('STARTTLS', 'starttls'); self.security.addItem('SSL / TLS', 'ssl')
            self.security.setCurrentIndex(max(0, self.security.findData(self.mail_state.get('security', 'starttls'))))
            self.password = field('SMTP кілті немесе қолданба құпиясөзі', password=True)
            self.password.setMaxLength(1024)
            self.password.setPlaceholderText('Сақталған кілтті сақтау үшін бос қалдырыңыз' if self.mail_state.get('has_password') else 'Сервис берген SMTP кілтін енгізіңіз')
            for title, widget in [('Жіберуші пошта', self.sender), ('SMTP пайдаланушысы', self.username), ('SMTP сервері', self.host), ('Порт', self.port), ('Қорғаныс', self.security), ('Қолданба құпиясөзі', self.password)]: form.addRow(title, widget)
            brevo = QPushButton('Brevo баптауларын қолдану'); brevo.clicked.connect(self.brevo_preset)
            form.addRow(brevo)
            preset = QPushButton('Gmail баптауларын қолдану'); preset.clicked.connect(self.gmail_preset)
            form.addRow(preset)
            hint = help_hint('Gmail үшін екі қадамды растауды қосып, қолданба құпиясөзін жасаңыз. Құпиясөз осы Windows пайдаланушысына байланыстырылып қорғалады.','Gmail құпиясөзі туралы')
            form.addRow(hint)
            help_button = QPushButton('Google қолданба құпиясөзін ашу')
            help_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl('https://myaccount.google.com/apppasswords')))
            form.addRow(help_button); layout.addWidget(self.smtp_area)
            self.save_button = QPushButton('Пошта баптауын сақтау'); self.save_button.setObjectName('primary')
            self.save_button.clicked.connect(self.save); layout.addWidget(self.save_button)
            self.test_button = QPushButton('Өзіме сынақ хатын жіберу')
            self.test_button.clicked.connect(self.send_test); layout.addWidget(self.test_button)
            self.test_hint = label(''); layout.addWidget(self.test_hint)
            self.mode.currentIndexChanged.connect(self.update_mode); self.update_mode()
        else:
            layout.addWidget(help_hint('Поштаны әкімші баптайды. Өз есебіңізді «Нәтижелер → Есепті поштаға жіберу» арқылы жіберуге болады.','Пошта туралы'))
        layout.addWidget(self.status); layout.addStretch(); self.refresh_status()

    def update_mode(self):
        self.smtp_area.setVisible(self.mode.currentData() == 'smtp')
        if hasattr(self, 'test_button'):
            self.test_button.setEnabled(self.mode.currentData() == 'smtp' and
                self.mail_state.get('mode') == 'smtp' and self.mail_state.get('configured', False))

    def show_brevo_help(self):
        dialog = QDialog(self); dialog.setWindowTitle('Brevo арқылы тіркелу хаттары')
        dialog.resize(620, 500); body = QVBoxLayout(dialog)
        body.addWidget(label('1. Brevo → SMTP & API → SMTP бөлімінде осы компьютерге бөлек SMTP кілтін жасаңыз. API кілтін қолданбаңыз.'))
        body.addWidget(label('2. Brevo-да жіберуші email расталған болуы керек. Жіберуші email мен SMTP логині — бөлек өрістер.'))
        body.addWidget(label('3. «Brevo баптауларын қолдану» басыңыз. Жіберуші email, Brevo берген SMTP логині және SMTP кілтін енгізіңіз. Сервер: smtp-relay.brevo.com · 587 · STARTTLS.'))
        body.addWidget(label('4. Баптауды сақтап, өзіңізге сынақ хатын жіберіңіз. Тіркелуші өзінің email адресін жазады; растау коды соған келеді.'))
        body.addWidget(label('Кілт осы Windows пайдаланушысына байланыстырылып сақталады. Кілтті, .env және mail-config.json файлдарын GitHub-қа жүктемеңіз.'))
        link = QPushButton('Brevo SMTP нұсқаулығын ашу')
        link.clicked.connect(lambda: QDesktopServices.openUrl(QUrl('https://help.brevo.com/hc/en-us/articles/7924908994450')))
        body.addWidget(link)
        close = QPushButton('Баптауға оралу'); close.clicked.connect(dialog.accept); body.addWidget(close)
        dialog.exec()

    def brevo_preset(self):
        if self.host.text().strip().lower() != 'smtp-relay.brevo.com':
            self.username.clear(); self.password.clear()
        self.host.setText('smtp-relay.brevo.com'); self.port.setValue(587)
        self.security.setCurrentIndex(self.security.findData('starttls'))
        self.mode.setCurrentIndex(self.mode.findData('smtp'))
        self.username.setPlaceholderText('Brevo → SMTP → Login')
        self.password.setPlaceholderText('Brevo SMTP кілті — API кілті емес')
        self.message('Brevo таңдалды. Жіберуші email, SMTP логині мен жаңа кілтті енгізіп, баптауды сақтаңыз.')

    def show_gmail_help(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Gmail-ді қосу: 5 қадам')
        dialog.resize(660, 580)
        outer = QVBoxLayout(dialog)
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        page = QWidget(); body = QVBoxLayout(page); body.setSpacing(16)
        body.addWidget(label('Бір Gmail — жобаның жіберушісі. Әр жаңа пайдаланушы өз email адресіне тіркелу кодын алады. Алушының Gmail құпиясөзі қажет емес.'))
        steps = [
            ('1. Google аккаунтына кіріңіз', 'Қауіпсіздік бөлімінен «Двухэтапная аутентификация» қосыңыз.',
             'Google қауіпсіздігін ашу', 'https://myaccount.google.com/security'),
            ('2. Қолданба құпиясөзін жасаңыз', '«Пароли приложений» бетіне кіріп, атауына SproutSpeak жазыңыз. «Создать» басқанда 16 таңбалы құпиясөз шығады.',
             'Қолданба құпиясөзін ашу', 'https://myaccount.google.com/apppasswords'),
        ]
        for title, description, caption, url in steps:
            body.addWidget(label(title)); body.addWidget(label(description))
            link = QPushButton(caption)
            link.clicked.connect(lambda checked=False, value=url: QDesktopServices.openUrl(QUrl(value)))
            body.addWidget(link)
        body.addWidget(label('3. Осы терезені жауып, «Gmail баптауларын қолдану» басыңыз. Жіберуші поштаға өз Gmail адресіңізді жазыңыз; SMTP пайдаланушысы да сол адрес болады.'))
        body.addWidget(label('4. Google берген қолданба құпиясөзін жасырылған өріске енгізіп, «Пошта баптауын сақтау» басыңыз. Негізгі Gmail құпиясөзін немесе растау SMS кодын қолданбаңыз.'))
        body.addWidget(label('5. «Өзіме сынақ хатын жіберу» басып, Gmail-дің кіріс және спам қалтасын тексеріңіз. Содан кейін жаңа аккаунт тіркегенде сол адамның email-іне растау коды жіберіледі.'))
        body.addWidget(label('«Пароли приложений» ашылмаса: екі қадамды растауды тексеріңіз. Кейбір жұмыс/оқу аккаунттарында немесе Advanced Protection қосылғанда бұл мүмкіндік шектеледі.'))
        scroll.setWidget(page); outer.addWidget(scroll)
        close = QPushButton('Баптауға оралу'); close.clicked.connect(dialog.accept); outer.addWidget(close)
        dialog.exec()

    def gmail_preset(self):
        if self.host.text().strip().lower() != 'smtp.gmail.com':
            self.password.clear()
        self.host.setText('smtp.gmail.com'); self.port.setValue(587)
        self.security.setCurrentIndex(self.security.findData('starttls'))
        if self.sender.text().strip(): self.username.setText(self.sender.text().strip())
        self.mode.setCurrentIndex(self.mode.findData('smtp'))

    def fill_gmail_username(self):
        if self.host.text().strip().lower() == 'smtp.gmail.com':
            self.username.setText(self.sender.text().strip())

    def refresh_status(self):
        self.mail_state = self.mail_service.mail_status()
        if self.mail_state.get('mode') == 'smtp':
            self.explanation.setText('SMTP · ' + ('Баптау сақталған. Байланысты сынақ хатымен тексеріңіз.' if self.mail_state.get('configured') else self.mail_state.get('error') or 'Жіберуші мекенжайы мен SMTP кілтін баптаңыз.'))
        else:
            self.explanation.setText('Демо режим · хат сыртқы поштаға жіберілмейді.')
        if self.admin:
            ready = self.mail_state.get('mode') == 'smtp' and self.mail_state.get('configured', False)
            self.test_hint.setText('Сақталған жіберушіге сынақ хат жіберіледі: ' + self.mail_state.get('sender', '')
                                   if ready else 'Сынақ хаты үшін алдымен Gmail/SMTP баптауын сақтаңыз.')
            self.update_mode()

    def save(self):
        if not self.admin: return
        self.fill_gmail_username()
        # Recheck current DB identity in case the page outlived a privilege change.
        try:
            actor = self.app.db.current(self.app.actor)
        except (ValueError, DatabaseError):
            return self.message('Аккаунтты тексеру мүмкін болмады. Жүйеге қайта кіріңіз.', True)
        if actor.get('role') not in ('admin', 'superadmin'):
            return self.message('Пошта баптауын өзгертуге рұқсат жоқ.', True)
        settings = {'mode':self.mode.currentData(), 'host':self.host.text().strip(), 'port':self.port.value(),
            'security':self.security.currentData(), 'sender':self.sender.text().strip(),
            'username':self.username.text().strip(), 'password':self.password.text()}
        self.run(lambda: self.mail_service.configure_mail(settings), self.save_button, self.saved)

    def saved(self, result):
        self.password.clear(); self.refresh_status()
        self.message('Баптау сақталды. Енді «Өзіме сынақ хатын жіберу» батырмасын басыңыз.' if self.mail_state.get('mode') == 'smtp' else 'Демо режим сақталды. Сыртқы поштаға хат жіберілмейді.')

    def send_test(self):
        if self.busy or not self.admin: return
        state = self.mail_service.mail_status()
        dirty = (self.host.text().strip() != str(state.get('host', ''))
                 or self.sender.text().strip() != state.get('sender', '')
                 or self.username.text().strip() != state.get('username', '')
                 or self.port.value() != state.get('port')
                 or self.security.currentData() != state.get('security')
                 or bool(self.password.text()))
        if dirty:
            return self.message('Алдымен өзгертілген пошта баптауларын сақтаңыз.', True)
        try:
            actor = self.app.db.current(self.app.actor)
        except (ValueError, DatabaseError):
            return self.message('Аккаунтты тексеру мүмкін болмады. Жүйеге қайта кіріңіз.', True)
        if actor.get('role') not in ('admin', 'superadmin'):
            return self.message('Сынақ хатын жіберуге рұқсат жоқ.', True)
        self.refresh_status()
        state = self.mail_state
        if self.mode.currentData() != 'smtp' or state.get('mode') != 'smtp' or not state.get('configured'):
            return self.message('Алдымен Gmail/SMTP баптауларын толық сақтаңыз.', True)
        recipient = state.get('sender', '')
        self.run(lambda: self.mail_service.send_message(recipient, 'SproutSpeak — пошта байланысын тексеру',
            'Бұл сынақ хаты SproutSpeak қосымшасындағы «Өзіме сынақ хатын жіберу» батырмасы арқылы сұралды. '
            'Хатта оқушы деректері мен есеп тіркемелері жоқ.'), self.test_button, self.test_sent)

    def test_sent(self, result):
        result = result or {}
        self.message(result.get('message', 'Сынақ хат әрекеті аяқталды. Кіріс және спам қалтасын тексеріңіз.'))


def profile(app, arg=None):
    actor = app.db.account_profile(app.actor)
    if actor.get('mode') != 'adult': raise ValueError('Жеке профиль ересек аккаунтына арналған.')
    widget = QWidget(); layout = QVBoxLayout(widget)
    title = label('Менің профилім'); title.setObjectName('title'); layout.addWidget(title)
    tabs = QTabWidget(); tabs.setAccessibleName('Профиль бөлімдері')
    tabs.addTab(ProfilePanel(app), 'Жеке деректер')
    tabs.addTab(PasswordPanel(app), 'Құпиясөз')
    tabs.addTab(MailSettingsPanel(app), 'Пошта')
    from assistant_ui import ServiceSettings
    tabs.addTab(ServiceSettings(app), 'AI және дауыс')
    layout.addWidget(tabs)
    from design_system import identity,decorate_panel
    layout.insertWidget(1,identity(actor.get('full_name') or actor['username'],'Аккаунт және байланыс деректері'))
    for i in range(tabs.count()):decorate_panel(tabs.widget(i),tabs.tabText(i),kind='mail' if i==2 else 'person' if i<2 else 'mic')
    tabs.setCurrentIndex({'password':1,'mail':2,'services':3}.get(arg,0))
    return widget


class ReportMailDialog(QDialog):
    def __init__(self, app, user_id=None, period='all', query='', profile_name=''):
        super().__init__(app)
        self.app, self.user_id, self.period, self.query = app, user_id, period, query
        self.actor = dict(app.actor); self.worker = None; self.busy = False; self.mailbox = None
        self.setWindowTitle('Есепті поштаға жіберу'); self.resize(640, 470)
        import mail_service
        state = mail_service.mail_status()
        layout = QVBoxLayout(self)
        self.mode_label = label('Нақты электрондық поштаға SMTP арқылы жіберіледі.' if state.get('mode') == 'smtp' else 'Жергілікті демонстрация: хат осы компьютерде сақталады. Сыртқы поштаға жіберілмейді.')
        layout.addWidget(self.mode_label)
        form = QFormLayout(); self.recipient = field('Алушының электрондық поштасы', app.actor.get('email', ''))
        self.recipient.setPlaceholderText('name@example.com'); self.recipient.setInputMethodHints(Qt.ImhEmailCharactersOnly)
        self.format = QComboBox(); self.format.setAccessibleName('Есеп форматы')
        for title, value in [('CSV кестесі', 'csv'), ('PDF құжаты', 'pdf'), ('HTML есебі', 'html')]: self.format.addItem(title, value)
        form.addRow('Алушы', self.recipient); form.addRow('Есеп форматы', self.format); layout.addLayout(form)
        profile_label = profile_name or ('Менің нәтижелерім' if user_id == app.actor.get('id') else 'Таңдалған профиль' if user_id is not None else 'Рұқсат етілген профильдер')
        period_label = {'all':'Барлық уақыт', 'week':'Соңғы 7 күн', 'today':'Бүгін'}.get(period,period)
        scope = 'Профиль: %s. Кезең: %s.' % (profile_label, period_label)
        if query: scope += '\nІздеу: %s' % query
        layout.addWidget(label(scope))
        layout.addWidget(help_hint('Таңдалған сүзгілерге сәйкес, рұқсат етілген дауыс және қолмен қайталау нәтижелері ғана жіберіледі.','Есеп құрамы'))
        self.status = label(''); self.status.setAccessibleName('Жіберу нәтижесі'); layout.addWidget(self.status)
        self.open_mail = QPushButton('Жергілікті хаттар папкасын ашу'); self.open_mail.hide()
        self.open_mail.clicked.connect(self.open_mailbox); layout.addWidget(self.open_mail)
        row = QHBoxLayout(); self.cancel_button = QPushButton('Жабу'); self.cancel_button.clicked.connect(self.reject)
        self.send_button = QPushButton('Жіберу'); self.send_button.setObjectName('primary'); self.send_button.clicked.connect(self.send)
        row.addWidget(self.cancel_button); row.addWidget(self.send_button); layout.addLayout(row)
        from design_system import dialog_header
        dialog_header(self,'Есепті поштаға жіберу','Таңдалған профиль мен кезең бойынша есеп.','mail')

    def send(self):
        if self.busy: return
        recipient = self.recipient.text().strip()
        if not recipient:
            self.status.setText('Алушының электрондық поштасын енгізіңіз.'); return
        self.busy = True; self.status.setText('Есеп жіберілуде…'); self.open_mail.hide()
        for control in (self.send_button, self.cancel_button, self.recipient, self.format): control.setEnabled(False)
        format_name = self.format.currentData()
        self.worker = Request(lambda: self.app.db.run_isolated('send_progress_report', self.actor, recipient, self.user_id, format_name, self.period, query=self.query), self.app)
        self.worker.finished.connect(self.mail_finished); self.worker.finished.connect(self.worker.deleteLater); self.worker.start()

    def mail_finished(self):
        worker, self.worker = self.worker, None; self.busy = False
        for control in (self.send_button, self.cancel_button, self.recipient, self.format): control.setEnabled(True)
        if worker.error:
            self.status.setText(worker.error); return
        result = worker.actor or {}
        self.status.setText(result.get('message', 'Жіберу әрекеті аяқталды.'))
        self.mailbox = result.get('mailbox_dir')
        if result.get('mode') != 'smtp' and not self.mailbox:
            import mail_service
            self.mailbox = mail_service.mail_status().get('mailbox_dir')
        self.open_mail.setVisible(bool(self.mailbox) and result.get('mode') != 'smtp')

    def open_mailbox(self):
        if self.mailbox and not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.mailbox))):
            self.status.setText('Хаттар папкасын ашу мүмкін болмады.')

    def reject(self):
        if not self.busy: super().reject()

    def closeEvent(self, event):
        if self.busy: event.ignore()
        else: super().closeEvent(event)
