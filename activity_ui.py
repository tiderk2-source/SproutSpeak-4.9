from ui_help import help_hint
"""Native, permission-filtered operation history with pagination."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QComboBox, QLineEdit, QVBoxLayout
from screens import button, column, data_table, grid_clear, label, line


ACTION_LABELS = {
    'login': 'Кіру', 'logout': 'Шығу', 'register': 'Тіркелу', 'register_account': 'Тіркелу',
    'account_registered': 'Аккаунт тіркелді', 'recovery_requested': 'Қалпына келтіру коды сұралды',
    'email_verified': 'Электрондық пошта расталды',
    'profile_updated': 'Профиль өзгертілді', 'profile_update': 'Профиль өзгертілді',
    'password_changed': 'Құпиясөз өзгертілді', 'password_reset': 'Құпиясөз қалпына келтірілді',
    'save_exercise': 'Жаттығу сақталды', 'delete_exercise': 'Жаттығу жойылды',
    'save_speech': 'Дауыс нәтижесі', 'save_result': 'Дауыссыз жаттығу нәтижесі',
    'analysis_saved': 'Талдау сақталды', 'report_exported': 'Есеп файлға сақталды',
    'report_sent': 'Есеп поштаға жіберілді', 'update_settings': 'Баптаулар өзгерді',
    'create_account': 'Аккаунт құрылды', 'update_account': 'Аккаунт өзгертілді',
    'unlink_user': 'Логопед байланысы үзілді',
    'plan_saved':'Бала жоспары сақталды','assignment_updated':'Жаттығу жоспары жаңарды','feedback_saved':'Логопед пікірі сақталды',
}


def build(app, arg=None):
    widget, layout = column('Әрекеттер тарихы')
    layout.addWidget(help_hint('Журнал кім, қашан және қандай әрекет жасағанын көрсетеді. Журнал қосылғанға дейінгі әрекеттер көрсетілмейді.','Тарих туралы'))
    search = QLineEdit(); search.setPlaceholderText('Әрекет сипаттамасы немесе логин')
    search.setAccessibleName('Әрекеттер тарихынан іздеу')
    action, period = QComboBox(), QComboBox()
    action.addItem('Барлық әрекеттер', '')
    for key, caption in ACTION_LABELS.items():
        action.addItem(caption, key)
    for caption, days in [('Барлық уақыт', 0), ('Бүгін', 1), ('Соңғы 7 күн', 7), ('Соңғы 30 күн', 30)]:
        period.addItem(caption, days)
    action.setAccessibleName('Әрекет түрі'); period.setAccessibleName('Тарих кезеңі')
    layout.addWidget(search); layout.addLayout(line(action, period))
    content = QVBoxLayout(); layout.addLayout(content)
    state = {'offset': 0, 'rows': []}
    count = label('', 'muted')
    prev = button('← Алдыңғы', lambda: turn(-50))
    nxt = button('Келесі →', lambda: turn(50))
    layout.addLayout(line(prev, count, nxt))
    def refresh(reset=True):
        if reset:
            state['offset'] = 0
        rows = app.db.activity_for(app.actor, search.text(), action.currentData(), period.currentData(), limit=51, offset=state['offset'])
        state['rows'] = rows[:50]
        grid_clear(content)
        if rows:
            content.addWidget(data_table(['Уақыты', 'Аккаунт', 'Әрекет', 'Нәтиже'], [
                (r['created_at'].astimezone().strftime('%d.%m.%Y %H:%M'), r['username'] or '—',
                 ACTION_LABELS.get(r['action'], r['action']), r['details']) for r in rows[:50]]))
        else:
            from design_system import empty_state
            content.addWidget(empty_state('Әрекеттер әлі жоқ','Сүзгіні өзгертіп көріңіз. Аккаунттағы әрекеттер осы жерде жиналады.','book'))
        prev.setEnabled(state['offset'] > 0); nxt.setEnabled(len(rows) > 50)
        count.setText('%s–%s' % (state['offset'] + 1, state['offset'] + len(rows[:50])) if rows else '0 әрекет')
    def turn(delta):
        state['offset'] = max(0, state['offset'] + delta)
        app.attempt(lambda: refresh(False))
    timer = QTimer(widget); timer.setSingleShot(True); timer.setInterval(250)
    timer.timeout.connect(lambda: app.attempt(refresh))
    search.textChanged.connect(lambda: timer.start())
    action.currentIndexChanged.connect(lambda: app.attempt(refresh))
    period.currentIndexChanged.connect(lambda: app.attempt(refresh))
    refresh()
    return widget
