from ui_help import help_hint
from datetime import date
from uuid import uuid4

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QFrame, QGridLayout, QHBoxLayout,
    QLineEdit, QProgressBar, QVBoxLayout, QWidget,
)

from content import ADULT_PRACTICE
from db import ALPHABET, SPECIAL
from theme import THEMES


def box():
    widget = QFrame()
    widget.setObjectName('card')
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(22, 20, 22, 20)
    layout.setSpacing(12)
    return widget, layout


def heading(text, app, size=30):
    from screens import label
    widget = label(text)
    widget.setStyleSheet('font-size: %spx; font-weight: 600; color: #243044;' %
                        max(size, app.actor['font_size']))
    return widget


def home(app, arg):
    from screens import button, column, label, line, own_results, panel, streak
    widget, layout = column('Жеке жаттығу кеңістігі')
    exercises = app.db.visible_exercises(app.actor)
    rows = own_results(app)
    by_id = {e['id']: e for e in exercises}
    if app.db.permissions(app.actor, 'save_results'):
        voice = app.db.speech_for(app.actor, app.actor['id'])
        rows += [dict(r, done_reps=1, finished=int(r['stars'] == 5),
                      letter=by_id.get(r['exercise_id'], {}).get('letter', '')) for r in voice]
        rows.sort(key=lambda r: r['created_at'], reverse=True)
    recent = next((by_id.get(r['exercise_id']) for r in rows
                   if r['exercise_id'] in by_id), None)
    featured = recent or next((e for e in exercises if e['letter'] == 'Қ'), None)
    featured = featured or (exercises[0] if exercises else None)
    if app.db.permissions(app.actor, 'stats'):
        totals = app.db.stats(app.actor)
        layout.addLayout(line(panel(str(totals['users']), 'Аккаунт'),
                              panel(str(totals['exercises']), 'Жаттығу'),
                              panel(str(totals['results']), 'Сақталған нәтиже')))
    else:
        count = sum(r['done_reps'] for r in rows
                    if r['created_at'][:10] == date.today().isoformat())
        layout.addLayout(line(panel('%s / %s' % (count, app.actor['daily_goal']),
                                    'Бүгінгі әрекет'),
                              panel('%s күн' % streak(rows), 'Жаттығу үздіксіздігі')))
    if featured:
        feature, inner = box()
        inner.addWidget(label('СОҢҒЫ ЖАТТЫҒУ' if recent else 'БАСТАУ ҮШІН', 'muted'))
        inner.addWidget(heading(featured['word'].capitalize(), app, 44))
        inner.addWidget(label('%s әрпі · %s · %s қайталау' %
                              (featured['letter'], featured['level'], featured['repeats']), 'muted'))
        inner.addWidget(button('Жаттығуды ашу', lambda: app.show_page('practice', featured), True))
        layout.addWidget(feature)
    else:
        layout.addWidget(panel('Жаттығулар әзірге жоқ', 'Кітапханаға жаттығу қосылғанда осы жерден бастай аласыз.'))
    layout.addWidget(heading('Қазақ тіліне тән әріптер', app, 24))
    accent, pale = THEMES[app.actor['theme']][1:]
    quick = QGridLayout()
    quick.setSpacing(10)
    for i, letter in enumerate(SPECIAL):
        tile = button(letter, lambda value=letter: app.show_page('library', value))
        tile.setMinimumHeight(58)
        tile.setStyleSheet('QPushButton {color: %s; background: %s; font-weight: 600;}' % (accent, pale))
        quick.addWidget(tile, i // 5, i % 5)
    layout.addLayout(quick)
    toggle = button('Барлық 42 әріпті көрсету', lambda: None)
    toggle.setCheckable(True)
    layout.addWidget(toggle)
    alphabet = QWidget()
    alphabet_grid = QGridLayout(alphabet)
    alphabet_grid.setContentsMargins(0, 0, 0, 0)
    completed = {r['letter'] for r in rows if r['finished']}
    for i, letter in enumerate(ALPHABET):
        tile = button(letter + (' ✓' if letter in completed else ''),
                      lambda value=letter: app.show_page('library', value))
        tile.setAccessibleName(letter + (' әрпі, жаттығу орындалған' if letter in completed else ' әрпі'))
        alphabet_grid.addWidget(tile, i // 7, i % 7)
    alphabet.setVisible(False)
    toggle.toggled.connect(alphabet.setVisible)
    toggle.toggled.connect(lambda value: toggle.setText('Әліпбиді жасыру' if value else 'Барлық 42 әріпті көрсету'))
    layout.addWidget(alphabet)
    return widget


def library(app,arg):
    from screens import library as illustrated_library
    return illustrated_library(app,arg)


def practice(app, arg):
    from screens import button, column, label, line
    exercise = next((e for e in app.db.visible_exercises(app.actor)
                     if arg and e['id'] == arg['id']), None)
    if not exercise:
        raise ValueError('Жаттығу қолжетімсіз.')
    widget, layout = column()
    layout.setSpacing(12)
    back = button('← Кітапхана', lambda: app.show_page('library', exercise['letter']))
    back.setMaximumWidth(220)
    layout.addLayout(line(back, heading(exercise['title'], app, 30)))
    material = ADULT_PRACTICE.get(exercise['letter'], {})
    sections = [[exercise['letter']], material.get('syllables', []),
                [exercise['word'].capitalize()], material.get('phrases', [])]
    if exercise['letter'] in ('Ъ', 'Ь'):
        sections[0] = []
    state = {'stage': 2, 'item': 0, 'count': 0, 'saved': False, 'request_id': str(uuid4())}
    group = QButtonGroup(widget)
    stages, tabs = QHBoxLayout(), []
    for i, text in enumerate(('Дыбыс', 'Буын', 'Сөз', 'Сөйлем')):
        tab = button(text, lambda value=i: switch(value))
        tab.setObjectName('stage')
        tab.setCheckable(True)
        tab.setEnabled(bool(sections[i]))
        if not sections[i]:
            tab.setToolTip('Бұл әріпке дайындық материалы әлі қосылмаған')
        group.addButton(tab)
        stages.addWidget(tab)
        tabs.append(tab)
    accent, pale = THEMES[app.actor['theme']][1:]
    widget.setStyleSheet('QPushButton#stage:checked {background: %s; color: %s; border-color: %s;}' %
                        (pale, accent, accent))
    layout.addLayout(stages)
    card, body = box()
    from design_system import Emblem
    body.addWidget(Emblem('book',size=76),0,Qt.AlignHCenter)
    kind = label('', 'muted', True)
    item = heading('', app, 48)
    item.setAlignment(Qt.AlignCenter)
    item.setMinimumHeight(90)
    instruction = label('', 'muted', True)
    body.addWidget(kind)
    body.addWidget(item)
    body.addWidget(instruction)
    browsing = QWidget()
    browse_row = QHBoxLayout(browsing)
    browse_row.setContentsMargins(0, 0, 0, 0)
    previous = button('← Алдыңғы', lambda: step(-1))
    next_item = button('Келесі →', lambda: step(1))
    browse_row.addWidget(previous)
    browse_row.addWidget(next_item)
    body.addWidget(browsing)
    to_word = button('Негізгі сөзге өту', lambda: switch(2), True)
    body.addWidget(to_word)
    practice_row = QHBoxLayout()
    practice_row.setSpacing(16)
    practice_row.addWidget(card, 4)
    session = QFrame()
    session.setObjectName('card')
    session_layout = QVBoxLayout(session)
    session_layout.setContentsMargins(20, 20, 20, 20)
    session_layout.setSpacing(10)
    counter = label('', 'muted')
    progress = QProgressBar()
    progress.setRange(0, exercise['repeats'])
    progress.setTextVisible(False)
    progress.setAccessibleName('Сөзді қайталау барысы')
    session_layout.addWidget(counter)
    session_layout.addWidget(progress)
    repeat_button = button('Қайталауды белгілеу', lambda: repeat(), True)
    repeat_button.setMinimumHeight(56)
    session_layout.addWidget(repeat_button)
    completion = label('', 'muted')
    session_layout.addWidget(completion)
    rating = QComboBox()
    rating.setAccessibleName('Жаттығуды өзіңіз бағалаңыз')
    for text, value in [('Өз бағам — міндетті емес', ''), ('Жеңіл болды', 'Жеңіл болды'),
                        ('Тағы қайталаймын', 'Тағы қайталаймын')]:
        rating.addItem(text, value)
    session_layout.addWidget(rating)
    can_save = app.db.permissions(app.actor, 'save_results')
    save = button('Нәтижені сақтау' if can_save else 'Аяқтау', lambda: complete())
    session_layout.addWidget(save)
    practice_row.addWidget(session, 3)
    layout.addLayout(practice_row)
    layout.addWidget(button('Микрофонмен жаттығуға оралу', lambda: app.show_page('practice', exercise)))
    layout.addWidget(help_hint('Қайталауды өзіңіз белгілейсіз. Бұл режимде сөз сәйкестігі бағаланбайды.','Дауыссыз дайындық'))

    def refresh():
        selected = state['stage']
        is_word = selected == 2
        tabs[selected].setChecked(True)
        kind.setText('НЕГІЗГІ ЖАТТЫҒУ' if is_word else
                     'ДАЙЫНДЫҚ · %s / %s' % (state['item'] + 1, len(sections[selected])))
        item.setText(sections[selected][state['item']])
        item.setStyleSheet('font-size: %spx; font-weight: 600; color: #243044;' %
                          (max(30, app.actor['font_size']) if selected == 3 else 48))
        custom = exercise['instruction']
        instruction.setText((custom if custom and custom != 'Үлгіні тыңда. Асықпай қайтала.' else
                             'Сөзді асықпай айтып, әр қайталауды белгілеңіз.') if is_word else
                            'Асықпай оқып айтыңыз. Бұл дайындық нәтижеге есептелмейді.')
        browsing.setVisible(not is_word and len(sections[selected]) > 1)
        previous.setEnabled(state['item'] > 0)
        next_item.setEnabled(state['item'] < len(sections[selected]) - 1)
        to_word.setVisible(not is_word)
        session.setVisible(is_word)
        counter.setText('%s / %s қайталау · %s' %
                        (state['count'], exercise['repeats'], exercise['word']))
        progress.setValue(state['count'])
        finished = state['count'] == exercise['repeats']
        repeat_button.setEnabled(not finished)
        save.setEnabled(finished and not state['saved'])
        completion.setText('Жаттығу аяқталды. Нәтижені сақтай аласыз.' if finished and can_save else
                           'Жаттығу аяқталды.' if finished else '')
        completion.setVisible(finished)

    def switch(index):
        if sections[index]:
            state['stage'], state['item'] = index, 0
            refresh()

    def step(delta):
        state['item'] = max(0, min(len(sections[state['stage']]) - 1, state['item'] + delta))
        refresh()

    def repeat():
        state['count'] = min(exercise['repeats'], state['count'] + 1)
        refresh()

    def complete():
        if state['saved'] or state['count'] != exercise['repeats']:
            return
        state['saved'] = True
        save.setEnabled(False)
        if can_save and not app.attempt(lambda: app.db.save_result(
                app.actor, exercise['id'], state['count'], True, rating.currentData(), request_id=state['request_id'])):
            state['saved'] = False
            refresh()
            return
        from quick_practice import current,advance
        short=current(app,exercise)
        if can_save and short:
            if exercise['id'] not in short['done']:short['done'].append(exercise['id'])
            advance(app,exercise)
        else:app.show_page('results' if can_save else 'library')
    refresh()
    return widget
