from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QFrame,QDialog,QLineEdit,
    QComboBox,QSpinBox,QCheckBox,QTextEdit,QTabWidget,QPushButton)
from design_system import card,heading,identity,empty_state,Emblem,dialog_header,CardGrid,text
from journey_widgets import AdaptivePair,SceneArt
from screens import button,column,label,line,grid_clear
from learning_content import CHILD_CHAPTERS
from db import SPECIAL


def child_detail(app,user_id):
    plan=app.db.child_plan(app.actor,user_id);person=plan['profile'];name=person['display_name'] or person['username']
    widget,layout=column()
    back=button('← Балалар тізімі',lambda:app.show_page('family' if app.db.permissions(app.actor,'family') else 'home'))
    back.setMaximumWidth(230)
    row=QHBoxLayout();row.setSpacing(20);row.addWidget(back,0,Qt.AlignVCenter)
    row.addWidget(heading(name+' · жеке жоспар'),1);layout.addLayout(row)
    layout.addWidget(identity(name,'Ата-ана берген қолжетімділік' if app.actor['role']=='therapist' else 'Жеке жаттығу кеңістігі',True))
    tabs=QTabWidget();tabs.setAccessibleName('Бала профилінің бөлімдері');layout.addWidget(tabs)
    page=QWidget();body=QVBoxLayout(page);body.setSpacing(18)
    goal_card,box=card('Күндік мақсат',tone='tintCard')
    goal=QSpinBox();goal.setRange(1,30);goal.setValue(plan['daily_goal']);goal.setSuffix(' сөз');goal.setAccessibleName('Баланың күндік мақсаты')
    box.addWidget(goal);sound_card,sounds_box=card('Жаттықтыратын дыбыстар')
    sound_row=QGridLayout();sounds=[]
    for i,sound in enumerate(SPECIAL):
        b=QPushButton(sound);b.setCheckable(True);b.setChecked(sound in plan['sounds']);b.setObjectName('soundChip');b.setAccessibleName(sound+' дыбысы')
        sound_row.addWidget(b,i//5,i%5);sounds.append(b)
    sounds_box.addLayout(sound_row);body.addWidget(AdaptivePair(goal_card,sound_card,(4,6),760))
    status=label('','muted');body.addWidget(status)
    def save():
        if app.attempt(lambda:app.db.save_child_plan(app.actor,user_id,goal.value(),[b.text() for b in sounds if b.isChecked()])):status.setText('Жоспар сақталды.')
    body.addWidget(button('Жоспарды сақтау',save,True))
    chapters=CardGrid(2)
    for key,title,description,words in CHILD_CHAPTERS:
        tile,inner=card(title,'Аяқталды' if plan['chapters'].get(key,0)>=3 else 'Жаттығуға дайын','softCard')
        inner.addWidget(label(' · '.join(w.capitalize() for w in words),'muted'));chapters.add(tile)
    body.addWidget(chapters);tabs.addTab(page,'Жоспар')
    assigned=QWidget();assigned_box=QVBoxLayout(assigned);assigned_box.setSpacing(16)
    assigned_box.addWidget(button('+ Жаттығу тағайындау',lambda:assignment_dialog(app,user_id),True))
    if not plan['assignments']:assigned_box.addWidget(empty_state('Әзірге тапсырма жоқ','Баланың жоспарына кітапханадан сөз қосыңыз.','book'))
    for exercise in plan['assignments']:
        tile,inner=card(exercise['word'].capitalize(),'%s дыбысы · %s' % (exercise['letter'],exercise['level']))
        def remove(e=exercise):
            from design_system import ask
            if ask(app,'Жоспардан алу',e['word']+' сөзін жоспардан аласыз ба?','Жоспардан алу'):
                if app.attempt(lambda:app.db.assign_exercise(app.actor,user_id,e['id'],True)):app.refresh()
        inner.addWidget(button('Жоспардан алу',remove));assigned_box.addWidget(tile)
    assigned_box.addStretch();tabs.addTab(assigned,'Жаттығулар')
    progress=QWidget();progress_box=QVBoxLayout(progress)
    voice=app.db.speech_for(app.actor,user_id);manual=app.db.results_for(app.actor,user_id)
    from family_ui import child_progress_summary
    progress_box.addWidget(empty_state('Баланың жаттығу жолы',child_progress_summary(voice,manual),'chart',lambda:app.show_page('results',user_id),'Толық нәтижелерді көру'))
    progress_box.addStretch();tabs.addTab(progress,'Нәтижелер')
    feedback=QWidget();feedback_box=QVBoxLayout(feedback)
    if app.actor['role'] in ('therapist','superadmin'):
        feedback_box.addWidget(button('+ Пікір жазу',lambda:feedback_dialog(app,user_id),True))
    comments=app.db.feedback_for(app.actor,user_id)
    for comment in comments:
        tile,inner=card(comment['word'].capitalize(),comment['created_at'].strftime('%d.%m.%Y')+' · '+comment['author'])
        inner.addWidget(label(comment['comment']));inner.addWidget(label('Ата-анаға көрінеді' if comment['shared'] else 'Тек авторға көрінеді','muted'));feedback_box.addWidget(tile)
    if not comments:feedback_box.addWidget(empty_state('Пікірлер осы жерде болады','Логопед жазған ортақ пікірді ата-ана көре алады.','book'))
    feedback_box.addStretch();tabs.addTab(feedback,'Логопед пікірі')
    return widget


def assignment_dialog(app,user_id):
    target=app.db.plan_subject(app.actor,user_id,True)
    visible={e['id'] for e in app.db.visible_exercises(target)}
    exercises=[e for e in app.db.visible_exercises(app.actor) if e['id'] in visible]
    dialog=QDialog(app);dialog.setWindowTitle('Жаттығу тағайындау');body=dialog_header(dialog,'Жаттығу тағайындау','Балаға қолжетімді сөздерді таңдаңыз.','book')
    search=QLineEdit();search.setPlaceholderText('Сөзді іздеу');search.setAccessibleName('Тағайындалатын сөзді іздеу');body.addWidget(search)
    pick=QComboBox();pick.setAccessibleName('Тағайындалатын жаттығу');body.addWidget(pick)
    description=label('','muted');body.addWidget(description)
    def refresh():
        pick.clear()
        for e in exercises:
            if search.text().casefold() in e['word'].casefold():pick.addItem(e['word'].capitalize()+' · '+e['letter'],e['id'])
        save.setEnabled(pick.count()>0)
    def selected():
        item=next((e for e in exercises if e['id']==pick.currentData()),None);description.setText(item['instruction'] if item else 'Сәйкес сөз табылмады.')
    def commit():
        if pick.currentData() and app.attempt(lambda:app.db.assign_exercise(app.actor,user_id,pick.currentData())):dialog.accept();app.refresh()
    save=button('Жоспарға қосу',commit,True);body.addLayout(line(button('Бас тарту',dialog.reject),save))
    search.textChanged.connect(refresh);pick.currentIndexChanged.connect(selected);refresh();dialog.exec()


def feedback_dialog(app,user_id):
    target=app.db.plan_subject(app.actor,user_id,True)
    dialog=QDialog(app);dialog.setWindowTitle('Логопед пікірі');dialog.resize(620,550)
    body=dialog_header(dialog,'Жаттығуға пікір',target['display_name'] or target['username'],'book')
    choice=QComboBox();choice.addItem('Жалпы пікір',None)
    for e in app.db.visible_exercises(target):choice.addItem(e['word'].capitalize(),e['id'])
    choice.setAccessibleName('Пікірге қатысты жаттығу');body.addWidget(choice)
    comment=QTextEdit();comment.setAccessibleName('Логопед пікірі');comment.setPlaceholderText('Келесі жаттығуға арналған қысқа, нақты ұсыныс…');body.addWidget(comment)
    shared=QCheckBox('Ата-анаға көрсету');shared.setChecked(True);body.addWidget(shared)
    def save():
        if app.attempt(lambda:app.db.save_feedback(app.actor,user_id,choice.currentData(),comment.toPlainText(),shared.isChecked())):dialog.accept();app.refresh()
    body.addLayout(line(button('Бас тарту',dialog.reject),button('Пікірді сақтау',save,True)));dialog.exec()


class WelcomeView(QWidget):
    def __init__(self,app):
        super().__init__();box=QVBoxLayout(self);box.setContentsMargins(36,24,36,24);box.setSpacing(20)
        box.addWidget(heading('Қазақша бірге сөйлейік.',eyebrow='SproutSpeak'))
        grid=CardGrid(2)
        for mode,title,description in [('child','Балаларға','Ойна. Тыңда. Сөздерді бірге айт.'),('adult','Ересектерге','Күнделікті оқиғаларда еркін сөйлес.')]:
            tile,inner=card(title,description);art=SceneArt(mode,True);art.setMinimumHeight(240);inner.addWidget(art)
            inner.addWidget(button('Танысу →',lambda m=mode:app.show_guest(m),True));grid.add(tile)
        box.addWidget(grid,1)
        box.addLayout(line(button('Аккаунтпен кіру',lambda:app.show_auth()),button('Тіркелу',lambda:app.show_auth('register'))))
