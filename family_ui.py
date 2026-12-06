from ui_help import help_hint
from PySide6.QtWidgets import QDialog, QFormLayout, QLineEdit, QVBoxLayout
from screens import button, column, label, line, panel, confirm
from design_system import card,identity,Emblem,CardGrid,empty_state,dialog_header,heading


def child_progress_summary(voice, manual):
    if not voice and not manual:
        return 'Әлі жаттыққан жоқ · алғашқы ойынды бастаңыз'
    parts = []
    if voice:
        parts.append('Соңғы %s дауыс әрекеті' % len(voice))
        scored = [row for row in voice if row['stars'] is not None]
        if scored:
            parts.append('соңғы бағаланған сөз: %s · %s/5' % (scored[0]['expected'], scored[0]['stars']))
    if manual:
        parts.append('Дауыссыз: %s әрекет · %s қайталау' %
                     (len(manual), sum(row['done_reps'] for row in manual)))
    return ' · '.join(parts)


def family(app, arg=None):
    widget, layout = column('Менің балаларым')
    def add():
        dialog = QDialog(app); dialog.setWindowTitle('Бала профилін қосу')
        body = dialog_header(dialog,'Бала профилін қосу','Әр баланың өз саяхат жолы мен нәтижелері болады.','person')
        name = QLineEdit(); name.setMaxLength(40); name.setAccessibleName('Баланың аты')
        body.addWidget(label('Баланың аты')); body.addWidget(name)
        def save():
            if app.attempt(lambda: app.db.create_child(app.actor, name.text())):
                dialog.accept(); app.refresh()
        body.addWidget(button('Профиль құру', save, True))
        body.addWidget(button('Бас тарту', dialog.reject)); dialog.exec()
    def adopt():
        dialog = QDialog(app); dialog.setWindowTitle('Бұрынғы бала аккаунтын қосу')
        body = dialog_header(dialog,'Бұрынғы аккаунтты қосу','Баланың бұрынғы нәтижелері сақталады.','person')
        fields=QFormLayout();body.addLayout(fields)
        login, password = QLineEdit(), QLineEdit(); password.setEchoMode(QLineEdit.Password)
        login.setAccessibleName('Баланың бұрынғы логині'); password.setAccessibleName('Баланың бұрынғы құпиясөзі')
        fields.addRow('Логин', login); fields.addRow('Құпиясөз', password)
        body.addWidget(help_hint('Құпиясөз аккаунтқа қолжетімділікті растайды.','Бұрынғы аккаунт туралы'))
        def save():
            if app.attempt(lambda: app.db.adopt_child(app.actor, login.text(), password.text())):
                dialog.accept(); app.refresh()
        body.addWidget(button('Қосу', save, True))
        body.addWidget(button('Бас тарту', dialog.reject)); dialog.exec()
    layout.addLayout(line(button('Бала қосу', add, True), button('Бұрынғы аккаунтты қосу', adopt)))
    kids = app.db.children(app.actor)
    if not kids:
        blank = panel('Алғашқы бала профилін қосыңыз', 'Балаға email немесе құпиясөз қажет емес.')
        blank.layout().addWidget(button('Өзім жаттығамын', app.switch_workspace))
        layout.addWidget(blank)
    cards=CardGrid(2);layout.addWidget(cards)
    for child in kids:
        name = child['display_name'] or child['username']
        attempts = app.db.speech_for(app.actor, child['id'])
        manual = app.db.results_for(app.actor, child['id'])
        detail = child_progress_summary(attempts, manual)
        child_card,child_box=card(name,detail)
        child_box.insertWidget(0,Emblem('person',True,90))
        plan=app.db.child_plan(app.actor,child['id'])
        chapter=next((c for c in __import__('learning_content').CHILD_CHAPTERS if plan['chapters'].get(c[0],0)<3),__import__('learning_content').CHILD_CHAPTERS[0])
        child_box.addWidget(label('Ағымдағы аялдама · '+chapter[1],'banner'))
        open_game = button('Баланың ойынына кіру', lambda c=child: app.start_child(c['id']), True)
        open_game.setEnabled(bool(child['active']))
        if not child['active']:
            child_box.addWidget(label('Профиль уақытша өшірілген. Әкімшіге хабарласыңыз.', 'muted'))
        child_box.addWidget(open_game)
        child_box.addLayout(line(
            button('Жеке жоспар', lambda c=child: app.show_page('child_detail', c['id'])),
            button('Логопедке рұқсат', lambda c=child: sharing(app, c))))
        cards.add(child_card)
    if kids:
        layout.addWidget(help_hint('Ойыннан қайту үшін «Ата-ана кабинетіне» батырмасын басып, өз құпиясөзіңізді енгізіңіз.','Ойыннан қайту'))
    return widget


def sharing(app, child):
    dialog = QDialog(app); dialog.setWindowTitle('Логопедке қолжетімділік')
    body = dialog_header(dialog,'Логопедке қолжетімділік','','person')
    body.addWidget(label('Логопед баланың нәтижелерін көріп, жаттығу ұсына алады.'))
    login = QLineEdit(); login.setAccessibleName('Логопед логині'); login.setPlaceholderText('Логопед логині')
    body.addWidget(login)
    def grant():
        if app.attempt(lambda: app.db.share_with_therapist(app.actor, child['id'], login.text())):
            dialog.accept(); app.refresh()
    body.addWidget(button('Қолжетімділік беру', grant, True))
    for person in app.db.child_therapists(app.actor, child['id']):
        def revoke(p=person):
            if app.attempt(lambda: app.db.revoke_therapist(app.actor, child['id'], p['id'])):
                dialog.accept(); app.refresh()
        body.addLayout(line(label(person['username']), button('Рұқсатты тоқтату', revoke)))
    body.addWidget(button('Жабу', dialog.reject)); dialog.exec()


def professional_home(app, arg=None):
    role=app.actor['role']
    widget,layout=column('Логопед кабинеті' if role=='therapist' else 'Басқару кеңістігі')
    layout.addWidget(label('ЛОГОПЕД' if role=='therapist' else 'СУПЕРӘКІМШІ' if role=='superadmin' else 'ӘКІМШІ','eyebrow'))
    if role=='therapist':
        from PySide6.QtWidgets import QWidget
        from screens import grid_clear
        people=[u for u in app.db.users_for(app.actor) if u['id']!=app.actor['id']]
        layout.addWidget(help_hint('Мұнда ата-анасы рұқсат берген балалар ғана көрсетіледі.','Клиенттерге қолжетімділік'))
        search=QLineEdit();search.setPlaceholderText('Баланың аты бойынша іздеу');search.setAccessibleName('Логопед клиентін іздеу');layout.addWidget(search)
        holder=QVBoxLayout();layout.addLayout(holder)
        def refresh():
            grid_clear(holder);cards=CardGrid(2);holder.addWidget(cards)
            found=[u for u in people if search.text().casefold() in (u['display_name'] or u['username']).casefold()]
            for person in found:
                tile,body=card(person['display_name'] or person['username'],'Ата-ананың рұқсаты бар')
                body.insertWidget(0,Emblem('person',True,76))
                body.addWidget(button('Жеке бетін ашу →',lambda u=person:app.show_page('child_detail',u['id']),True));cards.add(tile)
            if not found:holder.addWidget(empty_state('Клиент табылмады','Ата-ана өз кабинетінде логопедке қолжетімділік береді.','person'))
        search.textChanged.connect(refresh);refresh()
        layout.addWidget(button('Жаттығуларымды басқару',lambda:app.show_page('manage')))
    else:
        totals=app.db.stats(app.actor)
        grid=CardGrid(3)
        for title,detail,kind,route in [('Пайдаланушылар',str(totals['users'])+' аккаунт','person','users'),('Жаттығулар',str(totals['exercises'])+' оқу материалы','book','manage'),('Қызметтер','Пошта, дауыс және AI','mic','profile')]:
            tile,body=card(title,detail,'tintCard');body.insertWidget(0,Emblem(kind,size=90))
            body.addWidget(button('Ашу →',lambda r=route:app.show_page(r,'services' if r=='profile' else None),True));grid.add(tile)
        layout.addWidget(grid)
        layout.addWidget(button('Әрекеттер тарихы',lambda:app.show_page('history')))
    return widget
