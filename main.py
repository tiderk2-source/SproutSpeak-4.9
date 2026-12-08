
import sys

sys.dont_write_bytecode = True

from PySide6.QtCore import Qt, QThread, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QInputDialog, QLineEdit,
    QMessageBox, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget, QGraphicsOpacityEffect, QComboBox, QMenu,
)

from db import DB, DatabaseError
from theme import stylesheet
from auth import AuthView
import screens
import adults
import child_ui
import family_ui
import practice_ui
import account_ui
import analytics_ui
import activity_ui
import story_ui


class SproutSpeak(QWidget):
    def __init__(self):
        super().__init__()
        self.db = DB()
        self.actor = None
        self.page, self.arg = "home", None
        self.setWindowTitle("SproutSpeak 4.9 — Сөзден әңгімеге")
        self.resize(1280, 850)
        self.setMinimumSize(760, 480)
        self._recording = False
        self.stack = QStackedWidget()
        QVBoxLayout(self).addWidget(self.stack)
        self.show_welcome()
        if self.db.initial_password:
            box = QMessageBox(self)
            box.setWindowTitle("Алғашқы кіру")
            box.setText("Әкімші аккаунты құрылды. Құпиясөзді сақтап алыңыз.\n\nЛогин: superadmin\nҚұпиясөз: " + self.db.initial_password)
            box.setTextInteractionFlags(Qt.TextSelectableByMouse)
            box.addButton("Сақтап алдым", QMessageBox.AcceptRole)
            box.exec()

    def replace(self, widget):
        while self.stack.count():
            old = self.stack.widget(0)
            self.stack.removeWidget(old)
            old.deleteLater()
        self.stack.addWidget(widget)
        if self.actor and not self.actor.get('reduced_motion', False):
            effect = QGraphicsOpacityEffect(widget); widget.setGraphicsEffect(effect)
            transition = QPropertyAnimation(effect, b'opacity', widget)
            transition.setDuration(180); transition.setStartValue(.25); transition.setEndValue(1.0)
            transition.setEasingCurve(QEasingCurve.OutCubic)
            transition.finished.connect(lambda: widget.setGraphicsEffect(None))
            widget._transition = transition; transition.start()

    def stop_audio(self, except_panel=None):
        from audio_ui import ListenPanel
        for panel in self.findChildren(ListenPanel):
            if panel is not except_panel:
                panel.stop()

    def open_assistant(self, exercise=None, story=''):
        from assistant_ui import AssistantDialog
        if self.actor:self.db.current(self.actor)
        if exercise is None and isinstance(self.arg,dict) and self.arg.get('word'):
            exercise=self.arg
        mode=getattr(self.stack.currentWidget(),'mode','adult')
        recording = getattr(self, '_recording_panel', None)
        if recording:
            recording.cancel_job()
        self.stop_audio()
        dialog = AssistantDialog(self, exercise, story, mode)
        dialog.exec()

    def attempt(self, callback):
        try:
            callback()
            return True
        except (ValueError, DatabaseError) as error:
            text = str(error) if isinstance(error, ValueError) else "Дерекқормен байланыс үзілді. Docker Desktop жұмысын тексеріп, қосымшаны қайта ашыңыз."
            from PySide6.QtWidgets import QDialog
            from design_system import dialog_header
            box=QDialog(self);box.setWindowTitle('Хабарлама')
            layout=dialog_header(box,'Қайталап көрейік',text,'sprout')
            layout.addWidget(screens.button('Түсінікті',box.accept,True));box.exec()
            return False

    def button(self, text, callback, primary=False):
        button = QPushButton(text)
        button.setCursor(Qt.PointingHandCursor)
        if primary:
            button.setObjectName("primary")
        button.clicked.connect(lambda: self.attempt(callback))
        return button

    def show_auth(self, page='login'):
        self._quick_session=None
        self.actor = None
        self.account = None
        self.child_session = None
        self.setStyleSheet(stylesheet())
        view = AuthView(self)
        self.replace(view)
        if page in ('login', 'register'):
            view.show_page(page)

    def show_welcome(self):
        from workspace_ui import WelcomeView
        self.stop_audio(); self.actor=None; self.account=None; self.child_session=None
        self.setStyleSheet(stylesheet()); self.replace(WelcomeView(self))

    def show_guest(self, mode='adult'):
        from guest_ui import GuestPreview
        self.stop_audio()
        self.actor = None; self.account = None; self.child_session = None
        self.page, self.arg = 'guest', None
        self.setStyleSheet(stylesheet())
        view=GuestPreview(self); self.replace(view)
        if mode=='child':view.mode_picker.setCurrentIndex(1)

    def enter(self, actor):
        self._quick_session=None
        actor = self.db.current(actor)
        self.actor = actor
        self.account = actor
        self.child_manual_mode = False
        self.child_reduced_motion = actor.get('reduced_motion', False)
        self.child_session = None
        if actor.get('id'):
            self.db.audit_event(actor, 'login', 'Аккаунтқа кіру.')
        family = actor.get('role') == 'user' and actor.get('mode') == 'adult'
        self.adult_workspace = 'family' if family and (actor.get('registration_kind') == 'parent' or self.db.children(actor)) else 'self'
        self.show_page('family' if self.adult_workspace == 'family' else 'home')

    def switch_workspace(self):
        self.adult_workspace = 'self' if self.adult_workspace == 'family' else 'family'
        self.show_page('family' if self.adult_workspace == 'family' else 'home')

    def start_child(self, child_id):
        def start():
            child = self.db.activate_child(self.account, child_id)
            self.actor = child
            self.child_manual_mode = False
            self.child_session = None
            self.child_reduced_motion = child.get('reduced_motion', False)
            self.render_page('home')
        self.attempt(start)

    def return_to_adult(self):
        account = getattr(self, 'account', None)
        if not account or not account.get('id') or self.actor.get('_parent_session') != account['id']:
            # A direct child session can never restore a cached adult account.
            return
        from design_system import password_prompt
        self.stop_audio()
        panel=getattr(self,'_recording_panel',None)
        if panel:panel.cancel_job()
        password,ok=password_prompt(self,'Ата-ана бөліміне кіру','Жалғастыру үшін ересек аккаунтының құпиясөзін енгізіңіз.')
        if ok:
            def restore():
                actor = self.db.authenticate(account['username'], password)
                self.enter(actor)
                self.show_page('family')
            self.attempt(restore)

    def confirm_parent_access(self):
        account = getattr(self, 'account', None)
        if not account or self.actor.get('_parent_session') != account.get('id'):
            return False
        from design_system import password_prompt
        password,ok=password_prompt(self,'Ата-ананың растауы','Баптауды өзгерту үшін құпиясөзіңізді енгізіңіз.')
        if not ok:
            return False
        return self.attempt(lambda: self.db.authenticate(account['username'], password))

    def update_theme(self):
        self.actor = self.db.current(self.actor)
        self.setStyleSheet(stylesheet(self.actor))
        rail = self.findChild(QWidget, "sidebar")
        if rail:
            rail.setFixedWidth(max(215, self.actor['font_size'] * 10 + 18))
        rail_scroll = self.findChild(QScrollArea, 'sidebarScroll')
        if rail_scroll:
            rail_scroll.setFixedWidth(max(245, self.actor['font_size'] * 11 + 24) + 14)

    def show_page(self, page, arg=None):
        self.attempt(lambda: self.render_page(page, arg))

    def render_page(self, page, arg=None):
        if not self.actor or not self.actor.get('id') or self.actor.get('role') == 'guest':
            raise ValueError('Алдымен аккаунтыңызға кіріңіз.')
        try:
            self.update_theme()
        except ValueError:
            self.logout()
            raise ValueError("Аккаунт қолжетімсіз. Қайта кіріңіз.")
        allowed = self.db.permission_set(self.actor)
        can = lambda key: key in allowed
        if page == 'family' and not can('family'):
            raise ValueError('Бұл бөлім тек ересек клиентке қолжетімді.')
        if page in ("manage", "form") and not (can("manage_exercises") or can("own_exercises")):
            raise ValueError("Бұл әрекетке рұқсат жоқ.")
        if page == "users" and not can("stats") or page == "settings" and not can("settings"):
            raise ValueError("Бұл әрекетке рұқсат жоқ.")
        if page == "results" and self.actor["role"] == "admin":
            raise ValueError("Жеке нәтижелерді көруге рұқсат жоқ.")
        if page in ('profile', 'history', 'analytics') and (self.actor['mode'] != 'adult' or self.actor['role'] == 'guest'):
            raise ValueError('Бұл бөлім ересек аккаунтқа арналған.')
        if page == 'analytics' and not can('save_results'):
            raise ValueError('Оқу нәтижелеріне рұқсат жоқ.')
        self.page, self.arg = page, arg
        if page in ('family','child_detail'):
            self.adult_workspace = 'family'
        elif page in ('home', 'story', 'story_intro', 'story_map', 'library', 'practice', 'manual_practice') and can('family'):
            self.adult_workspace = 'self'
        child = self.actor["mode"] == "child"
        if child and page in ("home", "library", "practice", "results", "chapter", "intro", "sounds"):
            child_view = child_ui.build(self, page, arg)
            child_scroll = QScrollArea(); child_scroll.setWidgetResizable(True)
            child_scroll.setWidget(child_view)
            self.replace(child_scroll)
            return
        shell = QWidget()
        vertical = QVBoxLayout(shell)
        vertical.setContentsMargins(20, 10, 20, 12)
        vertical.setSpacing(10)
        compact = not child and self.actor["role"] == "user" and getattr(self,'adult_workspace','self')!='family'
        header = QHBoxLayout()
        brand = QLabel("SproutSpeak")
        brand.setObjectName("brand");brand.setStyleSheet("font-size:25px;")
        header.addWidget(brand)
        header.addStretch()
        family_workspace = can('family') and getattr(self, 'adult_workspace', 'self') == 'family'
        account_menu = None
        if compact:
            header.addWidget(self.button('Көмекші', self.open_assistant))
            account_button = self.button((self.actor.get('full_name') or self.actor['username']).split()[0], lambda: None)
            account_button.setObjectName('accountMenu')
            account_button.setAccessibleName('Аккаунт және қосымша бөлімдер')
            account_menu = QMenu(account_button)
            account_button.setMenu(account_menu)
            header.addWidget(account_button)
        else:
            if can('family'):
                family_workspace = getattr(self, 'adult_workspace', 'self') == 'family'
                switch = self.button('Жеке кабинет' if family_workspace else 'Ата-ана кабинеті', self.switch_workspace)
                switch.setAccessibleName('Жеке жаттығуға ауысу' if family_workspace else 'Ата-ана кабинетіне ауысу')
                header.addWidget(switch)
            if not child:
                username = screens.label(self.actor.get('full_name') or self.actor['username'], 'muted')
                username.setMaximumWidth(170)
                username.setToolTip(self.actor['username'])
                header.addWidget(username)
            header.addWidget(self.button("Шығу", self.request_logout))
            header.addWidget(self.button('Көмекші', self.open_assistant))
        vertical.addLayout(header)
        if getattr(self, 'pending_notice', ''):
            vertical.addWidget(screens.label(self.pending_notice, 'banner'))
            self.pending_notice = ''
        if self.actor["role"] == "guest":
            notice = QLabel("Тіркелсең, жетістіктерің сақталады" if child else "Қонақ режимі · Нәтижені сақтау үшін аккаунтпен кіріңіз")
            notice.setObjectName("banner")
            notice.setWordWrap(True)
            vertical.addWidget(notice)
        routes = [("Саяхат", "home"), ("Жаттығулар", "library")]
        if self.actor['role'] in ('therapist','admin','superadmin'):
            routes[0]=('Кабинет','home')
        if can('family'):
            routes = [('Менің балаларым','family'),('Нәтижелер','results')] if family_workspace else [('Саяхат', 'home'), ('Жаттығулар', 'library')]
        if self.actor["role"] != "admin" and not (can('family') and family_workspace):
            routes.append(("Нәтижелер", "results"))
        extras = []
        if (can("manage_exercises") or can("own_exercises")) and not (can('family') and family_workspace):
            extras.append(("Өз сөздерім" if can("family") else "Басқару", "manage"))
        if can("stats"):
            extras.append(("Пайдаланушылар", "users"))
        if not child and self.actor['role'] != 'guest':
            if can('save_results'):
                extras.append(('Талдау', 'analytics'))
            extras.append(('Әрекеттер тарихы', 'history'))
            extras.append(('Жеке профиль', 'profile'))
        if can("settings"):
            extras.append(("Баптаулар", "settings"))
        nav = QHBoxLayout() if child or compact else QVBoxLayout()
        if not child and not compact:
            nav.setContentsMargins(14, 20, 14, 16)
            nav.setSpacing(8)
            workspace_name = ('АТА-АНА КАБИНЕТІ' if can('family') and family_workspace else
                              'ЖЕКЕ ЖАТТЫҒУ' if can('family') else
                              'ҚОНАҚ РЕЖИМІ' if self.actor['role'] == 'guest' else
                              'ӘКІМШІЛІК' if self.actor['role'] in ('admin', 'superadmin') else 'ЛОГОПЕД КАБИНЕТІ')
            nav.addWidget(screens.label(workspace_name, "muted"))
            nav.addSpacing(12)
        compact = not child and self.actor['role'] == 'user' and not family_workspace
        for text, route in routes + ([] if child or compact else extras):
            button = self.button(text, lambda r=route: self.show_page(r))
            button.setCheckable(True)
            active = 'family' if page=='child_detail' and can('family') else 'home' if page in ('story','story_intro','story_map','child_detail') else "library" if page in ("practice", "manual_practice") else "manage" if page == "form" else 'family' if page == 'results' and can('family') and family_workspace else page
            button.setChecked(active == route)
            if not child:
                button.setObjectName("nav")
            nav.addWidget(button)
        if account_menu is not None:
            if can('family'):
                account_menu.addAction('Жеке жаттығу' if family_workspace else 'Менің балаларым', self.switch_workspace)
                account_menu.addSeparator()
            for caption, route in extras:
                account_menu.addAction(caption, lambda checked=False, r=route: self.show_page(r))
            account_menu.addSeparator()
            account_menu.addAction('Шығу', self.request_logout)
        if page == 'story_map':
            view=story_ui.map_page(self,arg)
        elif page == 'child_detail':
            from workspace_ui import child_detail
            view=child_detail(self,arg)
        elif page == 'story_intro':
            view=story_ui.introduction(self,arg)
        elif page == 'story':
            view = story_ui.story(self, arg)
        elif page == 'practice':
            view = practice_ui.practice(self, arg)
        elif page == 'manual_practice':
            view = adults.practice(self, arg)
        elif page == 'family':
            view = family_ui.family(self, arg)
        elif page == 'profile':
            view = account_ui.profile(self, arg)
        elif page == 'analytics':
            view = analytics_ui.build(self, arg)
        elif page == 'history':
            view = activity_ui.build(self, arg)
        elif page == 'home' and self.actor['role'] in ('therapist', 'admin', 'superadmin'):
            view = family_ui.professional_home(self, arg)
        elif page == 'home' and self.actor['mode'] == 'adult':
            view = story_ui.home(self, arg)
        else:
            view = getattr(adults, page)(self, arg) if not child and page in ("home", "library", "practice") else screens.build(self, page, arg)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(view)
        if child:
            for text, route in extras:
                header.insertWidget(1, self.button(text, lambda r=route: self.show_page(r)))
            vertical.addWidget(scroll, 1)
            vertical.addLayout(nav)
        elif compact:
            from navigation_layout import AdaptiveNavigation
            shell.navigation=AdaptiveNavigation(shell,vertical,header,nav,self.actor.get('font_size',18)>22)
            vertical.addWidget(scroll, 1)
        else:
            nav.addStretch()
            nav.addWidget(screens.label(screens.ROLES[self.actor["role"]], "muted"))
            rail = QWidget()
            rail.setObjectName("sidebar")
            rail.setLayout(nav)
            rail.setFixedWidth(max(215, self.actor['font_size'] * 10 + 18))
            rail_scroll = QScrollArea()
            rail_scroll.setObjectName('sidebarScroll')
            rail_scroll.setWidgetResizable(True)
            rail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            rail_scroll.setWidget(rail)
            rail_scroll.setFixedWidth(rail.width() + 14)
            row = QHBoxLayout()
            row.addWidget(rail_scroll)
            row.addWidget(scroll, 1)
            vertical.addLayout(row, 1)
        self.replace(shell)

    def refresh(self):
        self.show_page(self.page, self.arg)

    def request_logout(self):
        from design_system import ask
        if ask(self,'Аккаунттан шығу','Сақталған нәтижелеріңіз аккаунтта қалады.','Шығу','person'):
            self.logout()

    def logout(self):
        self.stop_audio()
        worker = getattr(self, '_speech_job', None)
        if worker and worker.isRunning():
            worker.requestInterruption()
        if self.actor and self.actor.get('id'):
            try:
                self.db.audit_event(self.actor, 'logout', 'Аккаунттан шығу.')
            except (ValueError, DatabaseError):
                pass  # A failed connection must never prevent ending the local session.
        self.child_session = None
        self.account = None
        self.show_auth()

    def closeEvent(self, event):
        self.stop_audio()
        running = [worker for worker in self.findChildren(QThread) if worker.isRunning()]
        if running:
            for worker in running:
                worker.requestInterruption()
            event.ignore()
            if not getattr(self, '_closing_pending', False):
                self._closing_pending = True
                self.setEnabled(False)
                self.setWindowTitle('SproutSpeak — ағымдағы әрекет аяқталған соң жабылады')
                self._close_timer = QTimer(self)
                self._close_timer.setInterval(150)
                def finish():
                    if not any(worker.isRunning() for worker in self.findChildren(QThread)):
                        self._close_timer.stop()
                        self.close()
                self._close_timer.timeout.connect(finish)
                self._close_timer.start()
            return
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        window = SproutSpeak()
    except (DatabaseError, ValueError) as error:
        box = QMessageBox()
        box.setWindowTitle("Дерекқор қолжетімсіз")
        box.setText(str(error) if isinstance(error, ValueError) else "PostgreSQL-ге қосылу мүмкін болмады. Docker Desktop ашық екенін тексеріп, жобадағы start.cmd файлын іске қосыңыз.")
        box.addButton("Түсінікті", QMessageBox.AcceptRole)
        box.exec()
        sys.exit(1)
    window.show()
    sys.exit(app.exec())
