from ui_help import help_hint
from datetime import date, timedelta
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QFileDialog, QFormLayout, QFrame, QGridLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
    QPushButton, QSizePolicy, QSpinBox, QTableWidget, QTableWidgetItem,
    QTextEdit, QVBoxLayout, QWidget,
)

from db import ALPHABET, SPECIAL
from theme import THEMES


ROLES = {'guest': 'Қонақ', 'user': 'Клиент', 'therapist': 'Логопед',
         'admin': 'Әкімші', 'superadmin': 'Суперәкімші'}


def label(text, name='', center=False):
    widget = QLabel(str(text))
    widget.setTextFormat(Qt.PlainText)
    widget.setWordWrap(True)
    widget.setObjectName(name)
    if center:
        widget.setAlignment(Qt.AlignCenter)
    return widget


def button(text, callback, primary=False):
    widget = QPushButton(text)
    widget.setCursor(Qt.PointingHandCursor)
    widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    if primary:
        widget.setObjectName('primary')
    widget.clicked.connect(lambda checked=False: callback())
    return widget


def column(title=''):
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(12, 10, 12, 18)
    layout.setSpacing(18)
    layout.setAlignment(Qt.AlignTop)
    if title:
        from visual_components import SceneBanner
        layout.addWidget(label(title,'title') if title.startswith('Сәлем,') else SceneBanner(title,tag='ЖЕКЕ КЕҢІСТІК',height=105))
    return widget, layout


def line(*widgets):
    layout = QHBoxLayout()
    layout.setSpacing(12)
    for widget in widgets:
        layout.addWidget(widget)
    return layout


def panel(text, detail=''):
    widget = QFrame()
    widget.setObjectName('card')
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.addWidget(label(text, 'title'))
    if detail:
        layout.addWidget(label(detail, 'muted'))
    return widget


def confirm(app, text):
    from design_system import ask
    return ask(app,'Әрекетті растау',text,'Растау')


def grid_clear(layout):
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()
        elif item.layout():
            grid_clear(item.layout())


def data_table(headers, rows):
    table = QTableWidget(len(rows), len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    table.setMinimumHeight(min(460, max(190, len(rows) * 58 + 65)))
    table.setWordWrap(True)
    table.setShowGrid(False)
    table.setAlternatingRowColors(True)
    table.horizontalHeader().setHighlightSections(False)
    for r, values in enumerate(rows):
        for c, value in enumerate(values):
            item = QTableWidgetItem(str(value))
            item.setToolTip(str(value))
            table.setItem(r, c, item)
    table.resizeRowsToContents()
    for row in range(table.rowCount()):table.setRowHeight(row,max(table.rowHeight(row),table.fontMetrics().height()+20))
    return table


def card(exercise, callback, child=False, compact=False):
    widget = button('', callback)
    widget.setMinimumHeight(128 if compact else 180 if child else 148)
    widget.setMinimumWidth(180 if child else 150)
    widget.setStyleSheet('QPushButton {background: %s; border-radius: 28px; min-height: %spx; padding: 0;}' %
                        (exercise['color'], 120 if compact else 176 if child else 144))
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(10, 8, 10, 8)
    layout.setSpacing(2 if compact else 6)
    for text, size in ((exercise['letter'] + ' ' + exercise.get('emoji', ''), 48 if compact else 64 if child else 42),
                       (exercise['word'].capitalize(), 28 if child else 23)):
        item = label(text, center=True)
        item.setAttribute(Qt.WA_TransparentForMouseEvents)
        item.setStyleSheet('background: transparent; font-size: %spx; font-weight: 600;' % size)
        layout.addWidget(item)
    widget.setToolTip(exercise.get('title', exercise['word']))
    widget.setAccessibleName(exercise['letter'] + ' — ' + exercise['word'])
    return widget


def own_results(app):
    if app.db.permissions(app.actor, 'save_results'):
        return app.db.results_for(app.actor, app.actor['id'])
    return []


def streak(rows):
    days = {row['created_at'][:10] for row in rows if row['finished']}
    day = date.today()
    if day.isoformat() not in days:
        day -= timedelta(days=1)
    count = 0
    while day.isoformat() in days:
        count += 1
        day -= timedelta(days=1)
    return count


def home(app, arg):
    widget, layout = column()
    exercises = app.db.visible_exercises(app.actor)
    rows = own_results(app)
    by_letter = {letter: next((e for e in exercises if e['letter'] == letter), None) for letter in ALPHABET}
    day_word = exercises[date.today().toordinal() % len(exercises)] if exercises else None
    layout.setSpacing(10)
    featured = [by_letter[letter] for letter in ['Қ', 'Ғ', 'Ң', 'Ө', 'Ә', 'Ү', 'Р', 'Ш'] if by_letter[letter]]
    completed = {r['exercise_id'] for r in rows if r['finished']}
    starter = next((e for e in featured if e['id'] not in completed), None)
    starter = starter or (featured[0] if featured else day_word)
    mascot = label('🐪', center=True)
    mascot.setStyleSheet('font-family: "Segoe UI Emoji"; font-size: 72px;')
    mascot.setFixedWidth(110)
    layout.addLayout(line(mascot, label('Сәлем! Бірге сөйлейік!', 'title', True)))
    play = button('▶ Ойнайық!', lambda: app.show_page('practice', starter), True)
    play.setMinimumHeight(64)
    play.setEnabled(starter is not None)
    layout.addWidget(play)
    layout.addWidget(label('Дыбысты таңда', center=True))
    grid = QGridLayout()
    grid.setSpacing(12)
    for index, exercise in enumerate(featured):
        tile = card(exercise, lambda e=exercise: app.show_page('practice', e), True, True)
        if exercise['id'] in completed:
            tile.layout().itemAt(1).widget().setText(exercise['word'].capitalize() + ' ✓')
            tile.setAccessibleName(exercise['word'] + ' — орындалды')
        grid.addWidget(tile, index // 4, index % 4)
    layout.addLayout(grid)
    layout.addWidget(button('Барлық әріптер мен жаттығулар →', lambda: app.show_page('library')))
    return widget



def library(app, arg):
    from web_catalog import WebCatalog
    widget,layout=column()
    exercises=app.db.visible_exercises(app.actor)
    catalog=WebCatalog(exercises,app.actor['mode']=='child',arg if arg in ALPHABET else None,app.actor.get('reduced_motion',False))
    def open_word(eid):
        exercise=next((e for e in exercises if e['id']==eid),None)
        if exercise:app.show_page('practice',exercise)
    catalog.view.setZoomFactor(max(1,min(1.45,app.actor.get('font_size',18)/18)))
    catalog.activated.connect(open_word);layout.addWidget(catalog,1)
    if app.db.permissions(app.actor,'own_exercises') or app.db.permissions(app.actor,'manage_exercises'):
        layout.addWidget(button('Жаттығуларды басқару',lambda:app.show_page('manage')))
    return widget


def child_practice(app, exercise):
    widget, layout = column()
    layout.setSpacing(10)
    layout.addWidget(button('← Жаттығуларға', lambda: app.show_page('library', exercise['letter'])))
    picture = label(exercise['emoji'] or exercise['letter'], center=True)
    picture.setStyleSheet('font-family: "Segoe UI Emoji"; font-size: 92px;')
    picture.setMinimumWidth(160)
    word = label(exercise['word'].capitalize(), 'hero', True)
    layout.addLayout(line(picture, word))
    layout.addWidget(label('Асықпай қайталап айт, содан кейін «Айттым» батырмасын бас.', center=True))
    if exercise['instruction'] and exercise['instruction'] != 'Үлгіні тыңда. Асықпай қайтала.':
        layout.addWidget(label(exercise['instruction'], 'muted', True))
    stars = label('☆ ☆ ☆ ☆ ☆', center=True)
    stars.setStyleSheet('font-size: 44px; color: #A56500;')
    counter = label('0 / %s рет' % exercise['repeats'], center=True)
    layout.addLayout(line(stars, counter))
    encouragement = label('Дайынсың ба?', center=True)
    layout.addWidget(encouragement)
    state = {'count': 0, 'saved': False}
    can_save = app.db.permissions(app.actor, 'save_results')

    def complete():
        if state['saved'] or state['count'] != exercise['repeats']:
            return
        state['saved'] = True
        next_button.setEnabled(False)
        if can_save:
            if not app.attempt(lambda: app.db.save_result(app.actor, exercise['id'], state['count'], True)):
                state['saved'] = False
                next_button.setEnabled(True)
                return
        available = app.db.visible_exercises(app.actor)
        index = next((i for i, item in enumerate(available) if item['id'] == exercise['id']), -1)
        next_item = available[index + 1] if 0 <= index < len(available) - 1 else None
        app.show_page('practice', next_item) if next_item else app.show_page('library')

    next_button = button('Сақтау және келесі →' if can_save else 'Келесі →', complete, True)
    next_button.setMinimumHeight(64)
    next_button.setVisible(False)

    def repeat():
        if state['count'] >= exercise['repeats']:
            return
        state['count'] += 1
        filled = state['count'] * 5 // exercise['repeats']
        stars.setText(' '.join(['★'] * filled + ['☆'] * (5 - filled)))
        counter.setText('%s / %s рет' % (state['count'], exercise['repeats']))
        done = state['count'] == exercise['repeats']
        say.setEnabled(not done)
        encouragement.setText('Жарайсың! Бәрін орындадың! 🎉' if done else 'Тамаша! Тағы бір рет айтып көр.')
        next_button.setVisible(done)

    from audio_ui import ListenPanel
    layout.addWidget(ListenPanel(app, exercise['word'], child=app.actor['mode'] == 'child',
                     cloud_allowed=exercise.get('owner_id') is None or app.actor.get('cloud_ai_consent', False), public_sample=exercise.get('owner_id') is None, parent=widget))
    say = button('✓ Айттым', repeat, True)
    say.setMinimumHeight(64)
    layout.addWidget(say)
    layout.addWidget(help_hint('Бұл режимде жұлдыздар қайталау санын көрсетеді; дауыс бағаланбайды.','Дауыссыз дайындық'))
    layout.addWidget(next_button)
    return widget


def practice(app, arg):
    exercise = next((e for e in app.db.visible_exercises(app.actor) if arg and e['id'] == arg['id']), None)
    if not exercise:
        raise ValueError('Жаттығу қолжетімсіз.')
    return child_practice(app, exercise)



def results(app, arg):
    widget, layout = column('Нәтижелер')
    page_actor_id = app.actor.get('id')
    family_view = app.db.permissions(app.actor, 'family') and getattr(app, 'adult_workspace', 'self') == 'family'
    if family_view:
        layout.addWidget(button('← Менің балаларыма оралу', lambda: app.show_page('family')))
    elif arg is not None and app.actor['role'] == 'therapist':
        layout.addWidget(button('← Балалар тізіміне оралу', lambda: app.show_page('home')))
    if app.actor['role'] == 'guest':
        layout.addWidget(panel('Әр қайталау — алға қадам!', 'Тіркелсең, жетістіктерің сақталады'))
        layout.addWidget(button('Жаттығуды жалғастыру', lambda: app.show_page('library'), True))
        return widget
    target = QComboBox()
    all_results = app.db.permissions(app.actor, 'all_results')
    linked = app.db.permissions(app.actor, 'links') or family_view
    if all_results:
        target.addItem('Барлық пайдаланушылар', None)
    elif not family_view:
        target.addItem('Менің нәтижелерім', app.actor['id'])
    if linked or all_results:
        people = app.db.children(app.actor) if app.db.permissions(app.actor, 'family') else app.db.users_for(app.actor)
        for person in people:
            if all_results or person['id'] != app.actor['id']:
                target.addItem(person.get('display_name') or person['username'], person['id'])
        index = target.findData(arg)
        if arg is not None and index >= 0:
            target.setCurrentIndex(index)
        target.setAccessibleName('Нәтижелері көрсетілетін профиль')
        layout.addWidget(target)
    period = QComboBox()
    period.setAccessibleName('Нәтиже кезеңі')
    period.addItems(['Барлық уақыт', 'Соңғы 7 күн', 'Бүгін'])
    search = QLineEdit()
    search.setPlaceholderText('Сөз немесе танылған мәтін бойынша іздеу')
    search.setAccessibleName('Нәтижелерден іздеу')
    sorting = QComboBox(); sorting.setAccessibleName('Нәтижелерді сұрыптау')
    for caption, key in [('Алдымен жаңа', 'newest'), ('Алдымен ескі', 'oldest'),
                         ('Жұлдыз: көп → аз', 'stars_desc'), ('Жұлдыз: аз → көп', 'stars_asc')]:
        sorting.addItem(caption, key)
    layout.addLayout(line(period, search, sorting))
    content = QVBoxLayout()
    layout.addLayout(content)
    def update():
        grid_clear(content)
        rows = app.db.results_for(app.actor, target.currentData())
        voice = app.db.speech_for(app.actor, target.currentData(), limit=None)
        limit = date.today() - timedelta(days=6) if period.currentIndex() == 1 else date.today()
        if period.currentIndex():
            rows = [r for r in rows if r['created_at'][:10] >= limit.isoformat()]
            voice = [r for r in voice if r['created_at'][:10] >= limit.isoformat()]
        query = search.text().strip().casefold()
        if query:
            rows = [r for r in rows if query in (r['word'] + ' ' + r['username']).casefold()]
            voice = [r for r in voice if query in (r['expected'] + ' ' + r['transcript'] + ' ' + r['username']).casefold()]
        order = sorting.currentData()
        rows.sort(key=lambda r: r['created_at'], reverse=order != 'oldest')
        if order.startswith('stars'):
            voice.sort(key=lambda r: (r['stars'] is None, -(r['stars'] or 0) if order == 'stars_desc' else r['stars'] or 0))
        else:
            voice.sort(key=lambda r: r['created_at'], reverse=order != 'oldest')
        from PySide6.QtWidgets import QTabWidget
        from design_system import card as surface,empty_state,CardGrid
        from analytics_ui import BarChart
        tabs=QTabWidget();content.addWidget(tabs)
        overview_page=QWidget();overview=QVBoxLayout(overview_page);overview.setSpacing(18)
        history_page=QWidget();history=QVBoxLayout(history_page);history.setSpacing(16)
        tabs.addTab(overview_page,'Менің жолым');tabs.addTab(history_page,'Жаттығу тарихы')
        if rows or voice:
            stats=CardGrid(3)
            for number,caption in [(len(voice)+len(rows),'Жаттығу әрекеті'),(len({r['expected'] for r in voice}|{r['word'] for r in rows}),'Қайталанған сөз'),(sum(r['done_reps'] for r in rows),'Дауыссыз қайталау')]:
                tile,box=surface(tone='tintCard');box.addWidget(label(str(number),'metric'));box.addWidget(label(caption,'muted'));stats.add(tile)
            overview.addWidget(stats)
            chart=BarChart('Соңғы жеті күндегі жаттығу әрекеттері')
            days=[date.today()-timedelta(days=i) for i in range(6,-1,-1)]
            chart.set_series([(d.strftime('%d.%m'),sum(r['created_at'][:10]==d.isoformat() for r in rows+voice)) for d in days])
            overview.addWidget(chart)
            overview.addWidget(button('Толық тарих пен есептер →',lambda:tabs.setCurrentIndex(1)))
        else:
            overview.addWidget(empty_state('Алғашқы қадамнан бастайық','Жаттығудан кейін нәтижелеріңіз осы жерде көрінеді.','chart',lambda:app.show_page('library'),'Жаттығу таңдау'))
        overview.addStretch()
        if app.actor['mode'] == 'adult':
            history.addWidget(button('Графиктер, салыстыру және ұсыныстар', lambda: app.show_page('analytics', target.currentData())))
        history.addWidget(label('Дауыс арқылы жаттығу', 'title'))
        history.addWidget(help_hint('Жұлдыздар танылған сөздің тапсырмаға сәйкестігін көрсетеді; жеке дыбыстың айтылуын бағаламайды.','Жұлдыздар нені білдіреді?'))
        if voice or rows:
            def export():
                from reporting import show_export_dialog, load_progress_report
                profile_id = target.currentData()
                chosen_period = ('all', 'week', 'today')[period.currentIndex()]
                chosen_query = search.text()
                def fresh_rows():
                    return load_progress_report(app.db, app.actor, profile_id, chosen_period,
                                                chosen_query, expected_actor_id=page_actor_id)
                show_export_dialog(app, title='SproutSpeak — оқу нәтижелері',
                    subtitle=target.currentText() + ' · ' + period.currentText(), rows_provider=fresh_rows,
                    on_saved=lambda path: app.db.audit_event(app.actor, 'report_exported',
                        'Оқу нәтижелері файлға сақталды.', subject_id=profile_id))
            def mail():
                from account_ui import ReportMailDialog
                ReportMailDialog(app, user_id=target.currentData(), period=('all', 'week', 'today')[period.currentIndex()], query=search.text(), profile_name=target.currentText()).exec()
            history.addLayout(line(button('Есепті көру және сақтау', lambda: app.attempt(export)), button('Есепті поштаға жіберу', mail)))
        if voice:
            history.addWidget(data_table(['Күні', 'Профиль', 'Тапсырма', 'Танылған сөз', 'Сәйкестік'],
                [(r['created_at'][:16].replace('T', ' '), r['username'], r['expected'], r['transcript'] or '—',
                  str(r['stars']) + '/5' if r['stars'] else 'Бағаланбады') for r in voice]))
        else:
            history.addWidget(label('Дауыс әрекеттері әзірге жоқ.', 'muted'))
        history.addWidget(label('Дауыссыз қайталау', 'title'))
        finished = sum(r['finished'] for r in rows)
        history.addWidget(panel('%s жаттығу · %s қайталау' % (finished, sum(r['done_reps'] for r in rows)), 'Орындалған әрекеттер'))
        if not rows:
            history.addWidget(label('Әзірге нәтиже жоқ. Бірге жаттығайық!', 'muted'))
        elif app.actor['mode'] == 'child':
            for r in rows:
                history.addWidget(panel(r['word'].capitalize(), '%s · %s рет · %s' % (r['created_at'][:10], r['done_reps'], r['self_rating'] or 'Аяқталды')))
        else:
            history.addWidget(data_table(['Күні', 'Пайдаланушы', 'Сөз', 'Қайталау', 'Өз бағасы'],
                [(r['created_at'][:16].replace('T', ' '), r['username'], r['word'], r['done_reps'], r['self_rating'] or '—') for r in rows]))
    target.currentIndexChanged.connect(lambda: app.attempt(update))
    period.currentIndexChanged.connect(lambda: app.attempt(update))
    sorting.currentIndexChanged.connect(lambda: app.attempt(update))
    timer = QTimer(widget); timer.setSingleShot(True); timer.setInterval(200)
    timer.timeout.connect(lambda: app.attempt(update))
    search.textChanged.connect(lambda: timer.start())
    update()
    return widget


def manage(app, arg):
    widget, layout = column('Жаттығуларды басқару')
    exercises = app.db.manageable_exercises(app.actor)
    if app.db.permissions(app.actor, 'links'):
        layout.addWidget(label('Байланыстырылған пайдаланушылар', 'title'))
        people = [p for p in app.db.users_for(app.actor) if p['id'] != app.actor['id']]
        for person in people:
            def detach(p=person):
                if confirm(app, p['username'] + ' пайдаланушысымен байланысты үзесіз бе?') and app.attempt(lambda: app.db.unlink_user(app.actor, p['id'])):
                    app.refresh()
            layout.addLayout(line(label(person['username']), button('Нәтижелері', lambda p=person: app.show_page('results', p['id'])), button('Байланысты үзу', detach)))
        if not people:
            layout.addWidget(label('Ата-ана рұқсат бергеннен кейін бала осы жерде көрінеді.', 'muted'))
    layout.addWidget(button('+ Жаттығу қосу', lambda: app.show_page('form'), True))
    if not exercises:
        layout.addWidget(panel('Өз жаттығуларыңыз әзірге жоқ', 'Дайын сөздер «Жаттығулар» бөлімінде бар. Өз сөзіңізді қосқыңыз келсе, жоғарыдағы батырманы басыңыз.'))
        return widget
    layout.addWidget(label('%s материал' % len(exercises),'banner'))
    table = data_table(['Әріп', 'Сөз', 'Атауы', 'Деңгей', 'Қайталау'],
                       [(e['letter'], e['word'], e['title'], e['level'], e['repeats']) for e in exercises])
    search, sorting = QLineEdit(), QComboBox()
    search.setPlaceholderText('Өз жаттығуларыңыздан іздеу')
    search.setAccessibleName('Басқарылатын жаттығулардан іздеу')
    for caption, key in [('Алдымен ескі', 'oldest'), ('Алдымен жаңа', 'newest'), ('Сөз бойынша', 'word_asc'), ('Деңгей бойынша', 'level')]:
        sorting.addItem(caption, key)
    layout.addLayout(line(search, sorting))
    layout.addWidget(table)
    def selected():
        return exercises[table.currentRow()] if 0 <= table.currentRow() < len(exercises) else None
    def edit():
        if selected():
            app.show_page('form', selected())
    def remove():
        exercise = selected()
        if exercise and confirm(app, '«%s» жаттығуын жоясыз ба?' % exercise['title']):
            if app.attempt(lambda: app.db.delete_exercise(app.actor, exercise['id'])):
                app.pending_notice = 'Жаттығу жойылды.'
                app.refresh()
    edit_button, delete_button = button('Өңдеу', edit), button('Жою', remove)
    layout.addLayout(line(edit_button, delete_button))
    def selection():
        edit_button.setVisible(selected() is not None)
        delete_button.setVisible(selected() is not None)
    table.itemSelectionChanged.connect(selection)
    def filtered():
        nonlocal exercises
        exercises = app.db.search_exercises(app.actor, query=search.text(), sort=sorting.currentData(), manageable=True)
        table.clearContents(); table.setRowCount(len(exercises))
        for index, exercise in enumerate(exercises):
            for col, key in enumerate(('letter', 'word', 'title', 'level', 'repeats')):
                table.setItem(index, col, QTableWidgetItem(str(exercise[key])))
        table.clearSelection(); table.setCurrentCell(-1, -1)
        table.resizeRowsToContents(); selection()
    timer = QTimer(widget); timer.setSingleShot(True); timer.setInterval(200)
    timer.timeout.connect(lambda: app.attempt(filtered))
    search.textChanged.connect(lambda: timer.start())
    sorting.currentIndexChanged.connect(lambda: app.attempt(filtered))
    selection()
    return widget


def form(app, arg):
    existing = arg or {}
    if existing and existing['id'] not in {e['id'] for e in app.db.manageable_exercises(app.actor)}:
        raise ValueError('Бұл жаттығуды өзгертуге рұқсат жоқ.')
    widget, layout = column('Жаттығуды өңдеу' if existing else 'Жаттығу қосу')
    from design_system import card as surface,Emblem
    from journey_widgets import AdaptivePair
    editor,editor_box=surface('Жаттығу деректері')
    preview,preview_box=surface('Алдын ала қарау',tone='apricotCard')
    fields = QFormLayout()
    fields.setRowWrapPolicy(QFormLayout.WrapLongRows)
    fields.setSpacing(16)
    letter = QComboBox()
    letter.addItems(['Әріпті таңдаңыз'] + ALPHABET)
    letter.setCurrentText(existing.get('letter', 'Әріпті таңдаңыз'))
    word, title, emoji = QLineEdit(existing.get('word', '')), QLineEdit(existing.get('title', '')), QLineEdit(existing.get('emoji', ''))
    level = QComboBox()
    level.addItems(['Жеңіл', 'Орташа', 'Қиын'])
    level.setCurrentText(existing.get('level', 'Жеңіл'))
    repeats = QSpinBox()
    repeats.setRange(1, 20)
    repeats.setValue(existing.get('repeats', 5))
    instruction = QTextEdit(existing.get('instruction', ''))
    instruction.setMinimumHeight(120)
    for text, field in [('Әріп *', letter), ('Сөз *', word), ('Атауы *', title), ('Деңгей', level),
                        ('Қайталау саны', repeats), ('Нұсқаулық', instruction), ('Эмодзи', emoji)]:
        fields.addRow(text, field)
    editor_box.addLayout(fields)
    editor_box.addWidget(label('* Міндетті өріс','muted'))
    from child_ui import MovingPicture
    illustration=MovingPicture({'word':existing.get('word','алма'),'emoji':existing.get('emoji','')},True)
    illustration.setMinimumHeight(180);preview_box.addWidget(illustration)
    preview_letter=label('','hero',True);preview_word=label('','title',True);preview_hint=label('','muted',True)
    for item in (preview_letter,preview_word,preview_hint):preview_box.addWidget(item)
    preview_box.addStretch()
    def refresh_preview():
        preview_letter.setText(letter.currentText() if letter.currentIndex() else 'Әріп')
        preview_word.setText(word.text().capitalize() or 'Сөздің көрінісі')
        illustration.exercise={'word':word.text() or 'алма','emoji':emoji.text() or letter.currentText()};illustration.update()
        preview_hint.setText(instruction.toPlainText() or 'Нұсқаулық осы жерде көрінеді.')
    letter.currentIndexChanged.connect(refresh_preview);word.textChanged.connect(refresh_preview);instruction.textChanged.connect(refresh_preview);emoji.textChanged.connect(refresh_preview)
    refresh_preview();layout.addWidget(AdaptivePair(editor,preview,(6,4),900,compact_first='left'))
    def save():
        data = {'letter': letter.currentText() if letter.currentIndex() else '', 'word': word.text(),
                'title': title.text(), 'level': level.currentText(), 'repeats': repeats.value(),
                'instruction': instruction.toPlainText(), 'emoji': emoji.text()}
        if app.attempt(lambda: app.db.save_exercise(app.actor, data, existing.get('id'))):
            app.pending_notice = 'Жаттығу сәтті сақталды.'
            app.show_page('manage')
    layout.addLayout(line(button('Бас тарту', lambda: app.show_page('manage')), button('Өзгерістерді сақтау' if existing else 'Жаттығуды сақтау', save, True)))
    return widget


def account_dialog(app, person=None, action='create'):
    dialog = QDialog(app)
    dialog.setWindowTitle('Аккаунт қосу' if action == 'create' else 'Құпиясөзді жаңарту' if action == 'password' else 'Рөлді өзгерту')
    dialog.setMinimumWidth(480)
    from design_system import dialog_header
    layout = dialog_header(dialog,dialog.windowTitle(),'Рөл пайдаланушыға қандай бөлімдер ашылатынын анықтайды.','person')
    fields = QFormLayout()
    username, password, role = QLineEdit(), QLineEdit(), QComboBox()
    password.setEchoMode(QLineEdit.Password)
    if action == 'create':
        fields.addRow('Логин', username)
    if action in ('create', 'password'):
        fields.addRow('Жаңа құпиясөз', password)
    if action in ('create', 'role'):
        for key in (('admin', 'therapist') if action == 'create' else ('user', 'therapist', 'admin', 'superadmin')):
            role.addItem(ROLES[key], key)
        if person:
            role.setCurrentIndex(role.findData(person['role']))
        fields.addRow('Рөл', role)
    layout.addLayout(fields)
    def save():
        if action == 'create':
            callback = lambda: app.db.create_account(app.actor, username.text(), password.text(), role.currentData(), 'adult')
        else:
            callback = lambda: app.db.update_account(app.actor, person['id'], action, password.text() if action == 'password' else role.currentData())
        if app.attempt(callback):
            dialog.accept()
    layout.addLayout(line(button('Бас тарту', dialog.reject), button('Сақтау', save, True)))
    if dialog.exec() == QDialog.Accepted:
        app.refresh()


def users(app, arg):
    widget, layout = column('Пайдаланушылар')
    people = app.db.users_for(app.actor)
    full = app.db.permissions(app.actor, 'roles')
    if full:
        layout.addWidget(button('+ Аккаунт қосу', lambda: account_dialog(app), True))
    request_labels = {'pending': 'Логопед · күтілуде', 'approved': 'Мақұлданды', 'rejected': 'Қабылданбады'}
    table = data_table(['Логин', 'Рөл', 'Режим', 'Күй', 'Өтінім'],
        [(p['username'], ROLES[p['role']], 'Бала' if p['mode'] == 'child' else 'Ересек', 'Белсенді' if p['active'] else 'Бұғатталған', request_labels.get(p.get('role_request_status'), '—')) for p in people])
    search=QLineEdit();search.setPlaceholderText('Аты немесе логині бойынша іздеу');search.setAccessibleName('Пайдаланушыны іздеу')
    role_filter=QComboBox();role_filter.addItem('Барлық рөлдер','')
    for key,caption in ROLES.items():
        if key!='guest':role_filter.addItem(caption,key)
    layout.addLayout(line(search,role_filter));layout.addWidget(table)
    selected_info=label('Аккаунтты таңдаңыз.','banner');layout.addWidget(selected_info)
    def filter_rows():
        for index,person in enumerate(people):
            match=search.text().casefold() in (person['username']+' '+person.get('full_name','')+' '+person.get('display_name','')).casefold()
            table.setRowHidden(index,not match or bool(role_filter.currentData() and role_filter.currentData()!=person['role']))
        table.clearSelection();table.setCurrentCell(-1,-1);selection()
    search.textChanged.connect(filter_rows);role_filter.currentIndexChanged.connect(filter_rows)
    def selected():
        return people[table.currentRow()] if 0 <= table.currentRow() < len(people) else None
    def change(action):
        person = selected()
        if not person:
            return
        if action in ('password', 'role'):
            account_dialog(app, person, action)
        elif confirm(app, ('«%s» аккаунтын жоясыз ба?' if action == 'delete' else '«%s» аккаунтының күйін өзгертесіз бе?') % person['username']):
            if app.attempt(lambda: app.db.update_account(app.actor, person['id'], action, not person['active'])):
                app.refresh()
    block = button('Бұғаттау', lambda: change('active'))
    reset = button('Құпиясөзді жаңарту', lambda: change('password'))
    role = button('Рөлді өзгерту', lambda: change('role'))
    remove = button('Аккаунтты жою', lambda: change('delete'))
    layout.addLayout(line(block, reset))
    layout.addLayout(line(role, remove))
    def review_request(approve):
        person = selected()
        if person and confirm(app, 'Логопед өтінімін мақұлдайсыз ба?' if approve else 'Логопед өтінімін қабылдамайсыз ба?'):
            if app.attempt(lambda: app.db.review_role_request(app.actor, person['id'], approve)):
                app.refresh()
    approve_request = button('Логопедті мақұлдау', lambda: review_request(True))
    reject_request = button('Өтінімді қабылдамау', lambda: review_request(False))
    layout.addLayout(line(approve_request, reject_request))
    def selection():
        person = selected()
        allowed = bool(person and (full or app.db.permissions(app.actor, 'stats') and person['role'] in ('user', 'therapist')))
        self_account = bool(person and person['id'] == app.actor['id'])
        last_super = bool(person and person['role'] == 'superadmin' and sum(p['role'] == 'superadmin' and p['active'] for p in people) <= 1)
        pending = bool(full and person and not self_account and person['active'] and person['role'] == 'user' and person.get('role_request_status') == 'pending')
        approve_request.setVisible(pending); reject_request.setVisible(pending)
        block.setVisible(allowed and not self_account and not last_super)
        reset.setVisible(allowed)
        role.setVisible(allowed and full and not self_account and not last_super)
        remove.setVisible(allowed and full and person['role'] in ('admin', 'therapist') and not self_account)
        selected_info.setText((person.get('full_name') or person['username'])+' · '+ROLES[person['role']] if person else 'Аккаунтты таңдаңыз.')
        if person:
            block.setText('Бұғаттау' if person['active'] else 'Бұғаттан шығару')
    table.itemSelectionChanged.connect(selection)
    selection()
    return widget


def settings(app, arg):
    from settings_ui import build
    return build(app,arg)


def build(app, page, arg=None):
    return {'home': home, 'library': library, 'practice': practice, 'results': results,
            'manage': manage, 'form': form, 'users': users, 'settings': settings}[page](app, arg)
