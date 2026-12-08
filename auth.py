from time import monotonic
from PySide6.QtCore import QEvent, QPointF, QRectF, QRegularExpression, QSize, Qt, QThread, QTimer, Slot, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPainter, QPainterPath, QPen, QPixmap, QRegularExpressionValidator
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QGridLayout, QLabel, QLineEdit, QPushButton,
    QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget, QMessageBox, QDialog, QComboBox, QToolTip,
)
from db import DatabaseError

STYLE = """
#auth { background: #FFF9F2; }
#auth QWidget { background: transparent; color: #202642; font-family: 'Segoe UI'; font-size: 16px; }
#auth QLabel { border: none; background: transparent; }
#auth QLabel#authHeading { font-size: 28px; font-weight: 700; }
#auth QLabel#authFieldLabel { font-size: 16px; font-weight: 600; }
#auth QLabel#authHint { color: #606780; font-size: 14px; }
#auth QLabel#authError { background: #FCEDEB; color: #9F1D14; padding: 10px; border-radius: 10px; }
#auth QLabel#authInfo { background: #E4EEF0; color: #202642; padding: 14px; border-radius: 12px; }
#auth QFrame#authDivider { background: #E2E3EF; border: none; min-height: 1px; max-height: 1px; }
#auth QFrame#authCard { background: #FFFEFA; border: 1px solid #E5DFD2; border-radius: 26px; }
#auth QFrame#authMessage {background:rgba(255,251,241,235);border:1px solid #FFFFFF;border-radius:26px;}
#auth QLabel#authSteps {color:#35615A;font-size:17px;line-height:1.8;}
#auth QFrame#authMessage QLabel#authBrandHeading{font-size:34px;color:#294B4C;}
#auth QWidget#authSegment { background: #EFF0F9; border-radius: 12px; }
#auth QPushButton { background: #FFFFFF; color: #202642; border: 2px solid #E2E3EF; border-radius: 12px; min-height: 46px; padding: 0 12px; font-size: 16px; font-weight: 600; }
#auth QPushButton:hover { background: #E4EEF0; border-color: #355F72; }
#auth QPushButton:focus { border: 2px solid #355F72; }
#auth QPushButton:disabled { background: #EFF0F9; color: #606780; border-color: #E2E3EF; }
#auth QPushButton#authPrimary { background: #355F72; color: #FFFFFF; border-color: #355F72; }
#auth QPushButton#authPrimary:hover { background: #284B5B; border-color: #284B5B; }
#auth QPushButton#authPrimary:focus { border-color: #202642; }
#auth QPushButton#authPrimary:disabled { background: #E4EEF0; color: #202642; border-color: #E2E3EF; }
#auth QPushButton#authTab { background: transparent; border-color: transparent; min-height: 36px; border-radius: 9px; }
#auth QPushButton#authTab:checked { background: #FFFFFF; color: #355F72; }
#auth QPushButton#authTab:focus { border-color: #355F72; }
#auth QPushButton#authChoice { text-align: left; min-height: 62px; padding: 0; }
#auth QPushButton#authChoice:checked { background: #E4EEF0; border-color: #355F72; }
#auth QPushButton#authChoice[guest="true"] { min-height: 90px; }
#auth QLineEdit { background: #FFFFFF; color: #202642; border: 2px solid #E2E3EF; border-radius: 10px; padding: 8px 12px; min-height: 30px; selection-background-color: #E4EEF0; selection-color: #202642; }
#auth QLineEdit:focus { border-color: #355F72; }
#auth QComboBox { background: #FFFFFF; color: #202642; border: 2px solid #E2E3EF; border-radius: 10px; padding: 8px 12px; min-height: 30px; }
#auth QComboBox:focus { border-color: #355F72; }
#auth QPushButton#authEye { background: transparent; border: 2px solid transparent; border-radius: 8px; min-width: 32px; max-width: 32px; min-height: 32px; max-height: 32px; padding: 0; }
#auth QPushButton#authEye:focus, #auth QPushButton#authEye:hover { background: #E4EEF0; border-color: #355F72; }
#auth QPushButton#authLink { border-color: transparent; color: #355F72; background: transparent; min-height: 36px; }
#auth QPushButton#authLink:focus { border-color: #355F72; }
#auth QPushButton#authInfoButton { min-height: 28px; max-height: 28px; min-width: 28px; max-width: 28px; padding: 0; border-radius: 14px; color: #355F72; font-size: 16px; }
#auth QScrollArea { border: none; background: #FFF9F2; }
#auth QScrollBar:vertical { background: #FFF9F2; width: 10px; }
#auth QScrollBar::handle:vertical { background: #A8BAB1; min-height: 32px; border-radius: 5px; }
#auth QScrollBar::add-line:vertical, #auth QScrollBar::sub-line:vertical { height: 0; }
#auth #authBrandPanel QLabel { color: #233441; font-size: 17px; }
#auth #authBrandPanel QLabel#authBrandName { font-size: 30px; font-weight: 700; }
#auth #authBrandPanel QLabel#authBrandHeading { font-size: 36px; font-weight: 700; }
"""

def text(value, name=''):
    label = QLabel(value); label.setTextFormat(Qt.PlainText)
    label.setWordWrap(True); label.setObjectName(name)
    return label

class Button(QPushButton):
    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.click(); event.accept()
        else:
            super().keyPressEvent(event)

def button(title, callback, name=''):
    item = Button(title); item.setObjectName(name)
    item.setCursor(Qt.PointingHandCursor); item.setAccessibleName(title)
    item.clicked.connect(lambda checked=False: callback())
    return item


def info_button(message):
    item=button('ⓘ',lambda:QToolTip.showText(item.mapToGlobal(item.rect().bottomLeft()),message,item),'authInfoButton')
    item.setToolTip(message);item.setAccessibleName('Қосымша ақпарат');item.setAccessibleDescription(message)
    return item

class Mark(QWidget):
    def __init__(self):
        super().__init__(); self.setFixedSize(56, 54)
        self.setAccessibleName('SproutSpeak логотипі')

    def paintEvent(self, event):
        painter = QPainter(self); painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen); painter.setBrush(QColor('#FFFFFF'))
        cloud = QPainterPath(); cloud.addRoundedRect(QRectF(2, 3, 52, 39), 12, 12)
        tail = QPainterPath(QPointF(14, 36)); tail.lineTo(14, 51); tail.lineTo(30, 37); tail.closeSubpath()
        painter.drawPath(cloud.united(tail)); painter.setPen(QPen(QColor('#355F72'), 2.8, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(28, 33), QPointF(28, 17)); painter.setBrush(QColor('#355F72'))
        leaves = QPainterPath(QPointF(28, 25)); leaves.cubicTo(17, 26, 15, 19, 17, 15); leaves.cubicTo(26, 14, 29, 19, 28, 25)
        leaves.moveTo(28, 20); leaves.cubicTo(28, 11, 35, 10, 40, 12); leaves.cubicTo(39, 20, 33, 23, 28, 20); painter.drawPath(leaves)

from visual_components import ArtworkPanel

class BrandPanel(ArtworkPanel):
    def __init__(self):
        super().__init__(False);self.setObjectName('authBrandPanel')
        layout=QVBoxLayout(self);layout.setContentsMargins(30,38,30,36);layout.setSpacing(18)
        brand=text('SproutSpeak','authBrandName');layout.addWidget(brand)
        layout.addStretch(2)
        message=QFrame();message.setObjectName('authMessage');box=QVBoxLayout(message);box.setContentsMargins(24,24,24,24);box.setSpacing(12)
        box.addWidget(text('Әр сөз — жаңа мүмкіндік.','authBrandHeading'))
        layout.addWidget(message);layout.addStretch(1)

class PasswordEdit(QLineEdit):
    def __init__(self):
        super().__init__(); self.setEchoMode(QLineEdit.Password)
        self.setTextMargins(0, 0, 40, 0); self.eye = button('', lambda: None, 'authEye')
        self.eye.setParent(self); self.eye.setFixedSize(36, 36)
        self.eye.setStyleSheet("QPushButton { background: transparent; border: 2px solid transparent; border-radius: 8px; min-width: 32px; max-width: 32px; min-height: 32px; max-height: 32px; padding: 0; } QPushButton:focus, QPushButton:hover { background: #E4EEF0; border-color: #355F72; }")
        self.eye.setCheckable(True); self.eye.toggled.connect(self.toggle)
        self.toggle(False)

    def resizeEvent(self, event):
        super().resizeEvent(event); self.eye.move(self.width() - 41, (self.height() - 36) // 2)

    def toggle(self, visible):
        self.setEchoMode(QLineEdit.Normal if visible else QLineEdit.Password); title = 'Құпиясөзді жасыру' if visible else 'Құпиясөзді көрсету'
        self.eye.setToolTip(title); self.eye.setAccessibleName(title)
        pixmap = QPixmap(48, 48); pixmap.fill(Qt.transparent)
        pixmap.setDevicePixelRatio(2); painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing); painter.setPen(QPen(QColor('#355F72'), 1.8, Qt.SolidLine, Qt.RoundCap))
        eye = QPainterPath(QPointF(2, 12)); eye.cubicTo(7, 4, 17, 4, 22, 12); eye.cubicTo(17, 20, 7, 20, 2, 12)
        painter.drawPath(eye); painter.drawEllipse(QPointF(12, 12), 3, 3)
        if visible:
            painter.drawLine(QPointF(3, 3), QPointF(21, 21))
        painter.end(); self.eye.setIcon(QIcon(pixmap))
        self.eye.setIconSize(QSize(24, 24))

class Request(QThread):
    def __init__(self, callback, parent):
        super().__init__(parent); self.callback, self.actor, self.error = callback, None, ''
        QApplication.instance().aboutToQuit.connect(self.wait)

    def run(self):
        try:
            self.actor = self.callback()
        except ValueError as error:
            self.error = str(error)
        except DatabaseError:
            self.error = 'Дерекқормен байланыс үзілді. Қосымшаны қайта іске қосыңыз.'
        except Exception:
            self.error = 'Әрекетті орындау мүмкін болмады. Қайталап көріңіз.'

class AuthView(QWidget):
    def __init__(self, app):
        super().__init__(); self.app, self.busy, self.worker, self.choice = app, False, None, -1
        self.setObjectName('auth'); self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(STYLE); self.fields, self.buttons, self.pages, self.errors = {}, {}, {}, {}
        self.success_callback = None; self.reset_mailbox = None
        self.registration_challenge = None; self.registration_mailbox = None; self.registration_resend_at = 0
        self.registration_timer = QTimer(self); self.registration_timer.setInterval(1000)
        self.registration_timer.timeout.connect(self.update_registration_resend)
        root = QHBoxLayout(self); root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16); root.setContentsMargins(18,18,18,18); self.brand_panel = BrandPanel(); root.addWidget(self.brand_panel, 5)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True)
        self.scroll.viewport().installEventFilter(self); root.addWidget(self.scroll, 7)
        surface = QWidget(); outer = QVBoxLayout(surface)
        outer.setContentsMargins(24, 24, 24, 24); self.card = QFrame()
        self.card.setObjectName('authCard'); self.card.setFixedWidth(510)
        layout = QVBoxLayout(self.card); layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(18); self.segment = QWidget()
        self.segment.setObjectName('authSegment'); row = QHBoxLayout(self.segment)
        row.setContentsMargins(4, 4, 4, 4); row.setSpacing(4)
        self.tabs = []
        for title, kind in [('Кіру', 'login'), ('Тіркелу', 'register')]:
            tab = button(title, lambda value=kind: self.show_page(value), 'authTab'); tab.setCheckable(True)
            tab.setAutoExclusive(True); row.addWidget(tab)
            self.tabs.append(tab)
        layout.addWidget(button('← Басты бет',app.show_welcome,'authLink'))
        self.stage=text('','authHint');layout.addWidget(self.stage)
        layout.addWidget(self.segment); self.stack = QStackedWidget()
        layout.addWidget(self.stack)
        for kind, title, subtitle in [('login', 'Қош келдіңіз!', 'Аккаунтыңызбен кіріп, жаттығуды жалғастырыңыз.'), ('register', 'Бірге бастайық.', 'Бала профилін кейін «Менің балаларым» бөлімінде қосуға болады.'), ('register_confirm', 'Поштаңызды растаңыз', 'Аккаунт хаттағы 6 таңбалы код расталғаннан кейін ашылады.'), ('reset_request', 'Құпиясөзді қалпына келтіру', 'Аккаунтыңызда сақталған электрондық поштаны енгізіңіз.'), ('reset_confirm', 'Кодты енгізіңіз', 'Хаттағы кодты және жаңа құпиясөзді енгізіңіз.')]:
            page = QWidget(); body = QVBoxLayout(page)
            body.setContentsMargins(0, 0, 0, 0); body.setSpacing(12)
            heading=QHBoxLayout();heading.addWidget(text(title,'authHeading'),1)
            if kind=='register':subtitle+=' Логопед өтінімін суперәкімші мақұлдайды.'
            heading.addWidget(info_button(subtitle));body.addLayout(heading)
            self.errors[kind] = text('', 'authError'); body.addWidget(self.errors[kind])
            self.errors[kind].hide(); self.pages[kind] = page
            self.stack.addWidget(page); self.build_form(kind, body)
        outer.addStretch(); outer.addWidget(self.card, 0, Qt.AlignHCenter)
        outer.addStretch(); self.scroll.setWidget(surface)
        self.show_page('login')

    def choice_card(self, title, subtitle, callback, guest=False):
        item = button(title, callback, 'authChoice'); item.setText('')
        item.setAccessibleDescription(subtitle); item.setProperty('guest', guest)
        body = QVBoxLayout(item); body.setContentsMargins(14, 8, 14, 8)
        body.setSpacing(3)
        for caption, name in [(title, 'authFieldLabel'), (subtitle, 'authHint')]:
            label = text(caption, name); label.setAttribute(Qt.WA_TransparentForMouseEvents)
            body.addWidget(label)
            if name == 'authFieldLabel':
                item.caption = label
        return item

    def build_form(self, kind, body):
        if kind == 'register_confirm':
            self.build_registration_confirmation(body)
            return
        if kind in ('reset_request', 'reset_confirm'):
            self.build_reset_form(kind, body)
            return
        self.fields[kind] = {}
        if kind == 'register':
            body.addWidget(text('Рөліңіз', 'authFieldLabel'))
            self.registration_role = QComboBox()
            self.registration_role.setAccessibleName('Тіркелу рөлі')
            self.registration_role.addItem('Ересек — өзім жаттығамын', 'adult')
            self.registration_role.addItem('Ата-ана — балама көмектесемін', 'parent')
            self.registration_role.addItem('Логопед — өтінім жіберу', 'therapist')
            self.registration_role.setToolTip('Бала профилі ата-ана кабинетінде қосылады. Логопед құқығы өтінім мақұлданған соң ашылады. Әкімшілік рөлдерді суперәкімші тағайындайды.')
            body.addWidget(self.registration_role)
        definitions = ([('full_name', 'Аты-жөніңіз'), ('email', 'Электрондық пошта')] if kind == 'register' else []) + [('username', 'Логин' if kind == 'register' else 'Электрондық пошта немесе логин'), ('password', 'Құпиясөз')] + ([('confirm', 'Құпиясөзді қайталаңыз')] if kind == 'register' else [])
        form_grid=QGridLayout() if kind=='register' else None
        positions={'full_name':(0,0,1),'email':(0,1,1),'username':(2,0,2),'password':(4,0,1),'confirm':(4,1,1)}
        if form_grid:
            form_grid.setHorizontalSpacing(14);form_grid.setVerticalSpacing(8);body.addLayout(form_grid)
        for key, caption in definitions:
            caption_label=text(caption,'authFieldLabel')
            if form_grid:
                row,col,span=positions[key];form_grid.addWidget(caption_label,row,col,1,span)
            else:body.addWidget(caption_label)
            field = PasswordEdit() if key in ('password', 'confirm') else QLineEdit()
            field.setMaxLength({'username':40, 'email':254, 'full_name':100}.get(key,128)); field.setAccessibleName(caption)
            if key == 'username' and kind == 'login':
                field.setMaxLength(254); field.setPlaceholderText('bakytbek@example.com')
            if key == 'email':
                field.setPlaceholderText('bakytbek@example.com'); field.setInputMethodHints(Qt.ImhEmailCharactersOnly)
            field.textChanged.connect(lambda value, page=kind: self.clear_error(page)); self.fields[kind][key] = field
            if form_grid:form_grid.addWidget(field,row+1,col,1,span)
            else:body.addWidget(field)
            if kind == 'register' and key == 'password':
                self.password_hint = text('Кемінде 8 таңба', 'authHint'); body.addWidget(self.password_hint)
                field.textChanged.connect(lambda value: self.password_hint.setText('Кемінде 8 таңба' if not value else 'Тағы %s таңба керек' % (8 - len(value)) if len(value) < 8 else 'Жарайды'))
        fields = self.fields[kind]; fields['username'].returnPressed.connect(fields['password'].setFocus)
        fields['password'].returnPressed.connect(fields['confirm'].setFocus if kind == 'register' else lambda: self.submit(kind))
        if kind == 'register':
            fields['full_name'].returnPressed.connect(fields['email'].setFocus)
            fields['email'].returnPressed.connect(fields['username'].setFocus)
            fields['confirm'].returnPressed.connect(lambda: self.submit(kind))
        self.buttons[kind] = button('Кіру' if kind == 'login' else 'Поштаға растау кодын жіберу', lambda: self.submit(kind), 'authPrimary'); body.addWidget(self.buttons[kind])
        if kind == 'login':
            self.login_notice = text('', 'authInfo'); self.login_notice.hide(); body.addWidget(self.login_notice)
            body.addWidget(button('Құпиясөзді ұмыттыңыз ба?', lambda: self.show_page('reset_request'), 'authLink'))
            from local_login_hint import hint_path
            if hint_path().is_file():
                self.saved_accounts_button=button('Аккаунттарды көру',self.show_saved_accounts)
                body.addWidget(self.saved_accounts_button)
            divider = QHBoxLayout()
            for index in range(3):
                part = text('', 'authHint') if index == 1 else QFrame()
                if index != 1:
                    part.setObjectName('authDivider'); part.setFrameShape(QFrame.HLine)
                divider.addWidget(part, 0 if index == 1 else 1)
            body.addLayout(divider)
            guest_row=QHBoxLayout()
            guest_row.addWidget(button('Тіркелмей қарау', lambda: self.app.attempt(self.app.show_guest)),1)
            guest_row.addWidget(info_button('Қосымшамен таныса аласыз. Жаттығулар аккаунтпен кіргеннен кейін ашылады.'))
            body.addLayout(guest_row)

    def show_saved_accounts(self):
        from local_login_hint import load_accounts,account_label
        accounts=load_accounts(self.app.db)
        dialog=QDialog(self);dialog.setWindowTitle('Осы компьютердегі аккаунттар');dialog.setObjectName('auth')
        dialog.setAttribute(Qt.WA_StyledBackground,True);dialog.setAutoFillBackground(True)
        dialog.setStyleSheet(STYLE+'QDialog#auth{background:#FFFEFA;} QDialog#auth QComboBox{background:#EFF3ED;color:#294B4C;border:1px solid #C8D7CC;border-radius:10px;padding:6px 12px;font-size:16px;}');dialog.setMinimumWidth(400)
        layout=QVBoxLayout(dialog);layout.setContentsMargins(24,24,24,24);layout.setSpacing(12)
        layout.addWidget(text('Аккаунтты таңдаңыз','authHeading'))
        if not accounts:
            layout.addWidget(text('Сақталған аккаунт қолжетімсіз. Құпиясөз өзгерген немесе аккаунт бұғатталған болуы мүмкін.'))
        else:
            select=QComboBox();select.setMinimumHeight(44);select.setAccessibleName('Аккаунт рөлі')
            for account in accounts:select.addItem(account_label(account),account)
            layout.addWidget(select)
            username=QLineEdit();username.setReadOnly(True);username.setAccessibleName('Сақталған логин')
            password=PasswordEdit();password.setReadOnly(True);password.setAccessibleName('Сақталған құпиясөз')
            layout.addWidget(text('Логин','authFieldLabel'));layout.addWidget(username)
            layout.addWidget(text('Құпиясөз','authFieldLabel'));layout.addWidget(password)
            def refresh():
                account=select.currentData();username.setText(account['username']);password.setText(account['password'])
                password.eye.setChecked(False);password.toggle(False)
            select.currentIndexChanged.connect(refresh);refresh()
            def fill():
                account=select.currentData()
                self.fields['login']['username'].setText(account['username'])
                self.fields['login']['password'].setText(account['password'])
                dialog.accept();self.buttons['login'].setFocus()
            layout.addWidget(button('Кіру өрістеріне қою',fill,'authPrimary'))
        layout.addWidget(button('Жабу',dialog.reject,'authLink'));dialog.exec()

    def login_help(self):
        box = QMessageBox(self); box.setWindowTitle('Кіруге көмек')
        box.setText('Поштаңызды немесе логиніңізді енгізіңіз. Жаңа аккаунт үшін «Тіркелу» бөлімін ашып, хаттағы кодты растаңыз.\n\nХат келмесе, спам қалтасын тексеріңіз. SMTP қосылмаса, әкімші «Жеке профиль → Пошта» бөлімінде баптау жасайды.')
        box.addButton('Түсінікті', QMessageBox.AcceptRole); box.exec()

    def build_registration_confirmation(self, body):
        self.fields['register_confirm'] = {}
        for key, caption in [('email', 'Электрондық пошта'), ('code', 'Растау коды')]:
            body.addWidget(text(caption, 'authFieldLabel')); field = QLineEdit()
            field.setAccessibleName(caption); field.setReadOnly(key == 'email')
            if key == 'email':
                field.setMaxLength(254)
            else:
                field.setMaxLength(6); field.setPlaceholderText('123456')
                field.setInputMethodHints(Qt.ImhDigitsOnly)
                field.setValidator(QRegularExpressionValidator(QRegularExpression('[0-9]{6}'), field))
                field.textChanged.connect(lambda value: self.clear_error('register_confirm'))
                field.returnPressed.connect(self.confirm_registration)
            self.fields['register_confirm'][key] = field; body.addWidget(field)
        self.registration_notice = text('', 'authInfo'); body.addWidget(self.registration_notice)
        self.registration_hint = text('Код 10 минутқа жарамды.', 'authHint')
        self.registration_hint.setToolTip('Хат келмесе, кіріс және спам қалталарын тексеріңіз.')
        body.addWidget(self.registration_hint)
        self.registration_mailbox_button = button('Демо хаттарды осы компьютерде ашу', self.open_registration_mailbox)
        self.registration_mailbox_button.hide(); body.addWidget(self.registration_mailbox_button)
        self.buttons['register_confirm'] = button('Растау және кіру', self.confirm_registration, 'authPrimary')
        body.addWidget(self.buttons['register_confirm'])
        self.buttons['register_resend'] = button('Кодты қайта жіберу', self.resend_registration)
        body.addWidget(self.buttons['register_resend'])
        from ui_help import help_hint
        body.addWidget(help_hint('Қайта жіберу басталғанда бұрынғы код жарамсыз болады. Хат жіберілмесе, 60 секундтан кейін қайта сұраңыз.','Код келмеді ме?'))
        self.buttons['register_back'] = button('← Деректерді өзгерту', lambda: self.show_page('register'), 'authLink')
        self.buttons['register_cancel'] = button('Бас тарту және кіруге оралу', lambda: self.show_page('login'), 'authLink')
        body.addWidget(self.buttons['register_back']); body.addWidget(self.buttons['register_cancel'])

    def registration_requested(self, email, result):
        self.registration_challenge = result['challenge_id']
        self.fields['register_confirm']['email'].setText(email)
        self.fields['register_confirm']['code'].clear()
        self.clear_registration_passwords()
        self.registration_delivered(result)
        self.show_page('register_confirm')

    def clear_registration_passwords(self):
        for key in ('password', 'confirm'):
            field = self.fields['register'][key]; field.clear(); field.eye.setChecked(False)

    def registration_delivered(self, result):
        self.registration_notice.setText(result.get('message', 'Код сұралды. Кіріс және спам қалталарын тексеріңіз.'))
        self.registration_mailbox = result.get('mailbox_dir') if result.get('mode') == 'local' else None
        self.registration_mailbox_button.setVisible(bool(self.registration_mailbox))
        self.registration_hint.setText('Код %s минутқа жарамды. Кіріс және спам қалталарын тексеріңіз.' % result.get('expires_minutes', 10))
        self.registration_resend_at = monotonic() + max(0, int(result.get('resend_after_seconds', 60)))
        self.registration_timer.start(); self.update_registration_resend()
        self.fields['register_confirm']['code'].setFocus()
        if getattr(self, 'current_page', None) == 'register_confirm': self.fit_card()

    def update_registration_resend(self):
        remaining = max(0, int(self.registration_resend_at - monotonic() + 0.999))
        item = self.buttons['register_resend']
        item.setText('Кодты қайта жіберу (%s с)' % remaining if remaining else 'Кодты қайта жіберу')
        item.setEnabled(bool(self.registration_challenge) and not self.busy and not remaining)
        if not remaining: self.registration_timer.stop()

    def confirm_registration(self):
        if self.busy or self.current_page != 'register_confirm' or not self.registration_challenge: return
        code = self.fields['register_confirm']['code'].text().strip()
        if len(code) != 6 or not code.isascii() or not code.isdigit():
            return self.show_error('Хаттағы 6 таңбалы кодты енгізіңіз.')
        challenge = self.registration_challenge
        self.request(lambda: self.app.db.run_isolated('confirm_registration', challenge, code),
                     self.buttons['register_confirm'], self.registration_confirmed)

    def registration_confirmed(self, actor):
        self.clear_pending_registration()
        self.fields['login']['password'].clear()
        if actor.get('role_request_status') == 'pending':
            QMessageBox.information(self, 'Өтінім жіберілді',
                'Поштаңыз расталды. Логопед өтінімін суперәкімші қарайды. Әзірге жеке жаттығулар қолжетімді.')
        self.app.enter(actor)

    def resend_registration(self):
        if self.busy or self.current_page != 'register_confirm' or not self.registration_challenge: return
        if monotonic() < self.registration_resend_at: return
        challenge = self.registration_challenge
        self.fields['register_confirm']['code'].clear()
        self.registration_notice.setText('Жаңа код сұралуда. Бұрынғы код енді жарамсыз.')
        self.registration_resend_at = monotonic() + 60
        self.registration_timer.start(); self.update_registration_resend()
        self.request(lambda: self.app.db.run_isolated('resend_registration_code', challenge),
                     self.buttons['register_resend'], self.registration_delivered)

    def clear_pending_registration(self):
        self.registration_challenge = None; self.registration_mailbox = None; self.registration_resend_at = 0
        self.registration_timer.stop(); self.clear_registration_passwords()
        for field in self.fields['register_confirm'].values(): field.clear()
        self.registration_notice.clear(); self.registration_mailbox_button.hide()
        self.update_registration_resend()

    def open_registration_mailbox(self):
        if self.registration_mailbox:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.registration_mailbox))):
                self.show_error('Хаттар папкасын ашу мүмкін болмады.')

    def build_reset_form(self, kind, body):
        self.fields[kind] = {}
        definitions = [('email', 'Электрондық пошта')]
        if kind == 'reset_confirm':
            definitions += [('code', 'Растау коды'), ('password', 'Жаңа құпиясөз'), ('confirm', 'Құпиясөзді қайталаңыз')]
        for key, caption in definitions:
            body.addWidget(text(caption, 'authFieldLabel'))
            field = PasswordEdit() if key in ('password', 'confirm') else QLineEdit()
            field.setAccessibleName(caption); field.setMaxLength(254 if key == 'email' else 12 if key == 'code' else 128)
            if key == 'email':
                field.setPlaceholderText('bakytbek@example.com'); field.setInputMethodHints(Qt.ImhEmailCharactersOnly)
                field.setReadOnly(kind == 'reset_confirm')
            if key == 'code': field.setInputMethodHints(Qt.ImhDigitsOnly)
            field.textChanged.connect(lambda value, page=kind: self.clear_error(page))
            self.fields[kind][key] = field; body.addWidget(field)
        if kind == 'reset_confirm':
            body.addWidget(text('Жаңа құпиясөз кемінде 8 таңбадан тұрады.', 'authHint'))
            self.reset_notice = text('', 'authInfo'); body.addWidget(self.reset_notice)
            self.mailbox_button = button('Демо хаттарды осы компьютерде ашу', self.open_reset_mailbox)
            self.mailbox_button.hide(); body.addWidget(self.mailbox_button)
        title = 'Код жіберу' if kind == 'reset_request' else 'Құпиясөзді жаңарту'
        self.buttons[kind] = button(title, lambda: self.submit_reset(kind), 'authPrimary')
        body.addWidget(self.buttons[kind])
        if kind == 'reset_confirm':
            body.addWidget(button('Басқа пошта немесе жаңа код', lambda: self.show_page('reset_request'), 'authLink'))
        body.addWidget(button('← Кіруге оралу', lambda: self.show_page('login'), 'authLink'))
        ordered = [field for field in self.fields[kind].values() if not field.isReadOnly()]
        for field, following in zip(ordered, ordered[1:]): field.returnPressed.connect(following.setFocus)
        ordered[-1].returnPressed.connect(lambda: self.submit_reset(kind))

    def submit_reset(self, kind):
        if self.busy: return
        fields = self.fields[kind]; email = fields['email'].text().strip()
        if not email:
            return self.show_error('Электрондық поштаны енгізіңіз.')
        if kind == 'reset_request':
            self.request(lambda: self.app.db.run_isolated('request_password_reset', email), self.buttons[kind],
                         lambda result: self.reset_requested(email, result))
        else:
            password = fields['password'].text()
            if password != fields['confirm'].text(): return self.show_error('Құпиясөздер сәйкес келмейді.')
            code = fields['code'].text().strip()
            if not code: return self.show_error('Хаттағы растау кодын енгізіңіз.')
            self.request(lambda: self.app.db.run_isolated('reset_password', email, code, password), self.buttons[kind], self.reset_finished)

    def reset_requested(self, email, result):
        result = result or {}
        self.fields['reset_confirm']['email'].setText(email)
        for key in ('code', 'password', 'confirm'): self.fields['reset_confirm'][key].clear()
        self.reset_mailbox = result.get('mailbox_dir') if result.get('mode') != 'smtp' else None
        self.mailbox_button.setVisible(bool(self.reset_mailbox))
        self.reset_notice.setText(result.get('message', 'Егер пошта тіркелген болса, қалпына келтіру коды жіберілді.'))
        self.show_page('reset_confirm')

    def reset_finished(self, result):
        for key in ('password', 'confirm', 'code'): self.fields['reset_confirm'][key].clear()
        self.fields['login']['password'].clear(); self.show_page('login')
        self.login_notice.setText('Құпиясөз жаңартылды. Жаңа құпиясөзбен кіріңіз.')
        self.login_notice.show(); self.fit_card()

    def open_reset_mailbox(self):
        if self.reset_mailbox:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.reset_mailbox))):
                self.show_error('Хаттар папкасын ашу мүмкін болмады.')

    def eventFilter(self, watched, event):
        if watched is self.scroll.viewport() and event.type() == QEvent.Resize:
            self.card.setFixedWidth(max(420, min(510, event.size().width() - 48)))
            if hasattr(self, 'current_page'):
                self.fit_card()
        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        self.brand_panel.setVisible(event.size().width() >= 1000)
        super().resizeEvent(event)

    def fit_card(self):
        page = self.pages[self.current_page]; page.ensurePolished()
        layout = page.layout(); layout.invalidate()
        self.stack.setFixedHeight(max(layout.minimumSize().height(), layout.heightForWidth(self.card.width() - 70)))

    def show_page(self, kind):
        if kind not in self.pages:
            kind = 'login'
        if self.busy:
            return
        if getattr(self, 'current_page', None) == 'register_confirm' and kind != 'register_confirm':
            self.clear_pending_registration()
        elif getattr(self, 'current_page', None) == 'register' and kind != 'register':
            self.clear_registration_passwords()
        self.current_page = kind; self.segment.setVisible(kind in ('login', 'register'))
        self.stage.setText({'login':'ҚАЙТА ҚОШ КЕЛДІҢІЗ','register':'1 / 2  ·  АККАУНТ ҚҰРУ','register_confirm':'2 / 2  ·  ПОШТАНЫ РАСТАУ','reset_request':'1 / 2  ·  ҚОЛЖЕТІМДІЛІКТІ ҚАЛПЫНА КЕЛТІРУ','reset_confirm':'2 / 2  ·  ЖАҢА ҚҰПИЯСӨЗ'}.get(kind,''))
        self.stage.setVisible(kind!='login')
        for index, key in enumerate(('login', 'register')):
            self.tabs[index].setChecked(kind == key)
        for key, page in self.pages.items():
            policy = QSizePolicy.Preferred if key == kind else QSizePolicy.Ignored; page.setSizePolicy(policy, policy)
            self.clear_error(key)
        self.stack.setCurrentWidget(self.pages[kind]); self.fit_card()
        self.scroll.verticalScrollBar().setValue(0)
        target = self.fields[kind]['code'] if kind in ('reset_confirm', 'register_confirm') else self.fields[kind]['email'] if kind == 'reset_request' else self.fields[kind]['full_name'] if kind == 'register' else self.fields[kind]['username']
        QTimer.singleShot(0, target, target.setFocus)

    def clear_error(self, kind):
        self.errors[kind].clear(); self.errors[kind].hide()
        if hasattr(self, 'current_page') and kind == self.current_page:
            self.fit_card()

    def show_error(self, message):
        error = self.errors[self.current_page]; error.setText(message)
        error.show(); self.fit_card()
        QTimer.singleShot(0, self, lambda: self.scroll.ensureWidgetVisible(error))

    def submit(self, kind):
        if self.busy:
            return
        values = self.fields[kind]; username, password = values['username'].text(), values['password'].text()
        if kind == 'register':
            if password != values['confirm'].text():
                return self.show_error('Құпиясөздер сәйкес келмейді.')
            full_name, email = values['full_name'].text().strip(), values['email'].text().strip()
            if not full_name or not email: return self.show_error('Аты-жөніңізді және электрондық поштаны енгізіңіз.')
            registration_kind = self.registration_role.currentData()
            callback = lambda: self.app.db.run_isolated('begin_registration', username, password, full_name, email, registration_kind)
            self.request(callback, self.buttons[kind], lambda result: self.registration_requested(email, result))
            return
        else:
            callback = lambda: self.app.db.run_isolated('authenticate', username, password)
        self.request(callback, self.buttons[kind])

    def request(self, callback, source, on_success=None):
        if self.busy:
            return
        self.busy = True; self.clear_error(self.current_page); self.success_callback = on_success or self.app.enter
        self.source = getattr(source, 'caption', source); self.source_text = self.source.text()
        self.source.setText('Күте тұрыңыз…'); self.card.setEnabled(False)
        self.worker = Request(callback, self.app); self.worker.finished.connect(self.finish)
        self.worker.finished.connect(self.worker.deleteLater); self.worker.start()

    @Slot()
    def finish(self):
        worker, self.worker = self.worker, None; self.busy = False
        self.card.setEnabled(True); self.source.setText(self.source_text)
        self.update_registration_resend()
        if worker.error:
            self.show_error(worker.error)
        else:
            try:
                self.success_callback(worker.actor)
            except (ValueError, DatabaseError):
                self.show_error('Аккаунтты ашу мүмкін болмады. Қайта кіріп көріңіз.')
