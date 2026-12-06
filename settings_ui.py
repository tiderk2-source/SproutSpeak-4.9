from PySide6.QtCore import Qt,QSettings
from PySide6.QtWidgets import QWidget,QVBoxLayout,QComboBox,QSpinBox,QSlider,QCheckBox,QDialog,QHBoxLayout
from design_system import card,Emblem,CardGrid,dialog_header
from screens import column,label,button,line
from theme import THEMES


def build(app,arg=None):
    app.db._require(app.actor,'settings')
    widget,layout=column('Баптаулар')
    grid=CardGrid(2);layout.addWidget(grid)
    view,body=card('Көрініс');body.insertWidget(0,Emblem('book',size=68))
    theme=QComboBox();theme.setAccessibleName('Түс тақырыбы')
    for i,item in enumerate(THEMES):theme.addItem(item[0],i)
    theme.setCurrentIndex(app.actor['theme']);body.addWidget(label('Түс тақырыбы'));body.addWidget(theme)
    font=QComboBox();font.setAccessibleName('Мәтін өлшемі')
    for title,size in [('Қалыпты',18),('Үлкен',22),('Өте үлкен',26)]:font.addItem(title,size)
    font.setCurrentIndex(max(0,font.findData(app.actor['font_size'])));body.addWidget(label('Мәтін өлшемі'));body.addWidget(font)
    motion=QCheckBox('Анимацияны азайту');motion.setChecked(app.actor.get('reduced_motion',False));body.addWidget(motion);grid.add(view)
    sound,body=card('Дыбыс');body.insertWidget(0,Emblem('mic',size=68))
    prefs=QSettings('SproutSpeak','Desktop');volume=QSlider(Qt.Horizontal);volume.setRange(0,100);volume.setValue(int(prefs.value('volume',80)));volume.setAccessibleName('Үлгі дыбысының деңгейі')
    value=label(str(volume.value())+'%','metric');body.addWidget(value);body.addWidget(volume);volume.valueChanged.connect(lambda v:value.setText(str(v)+'%'))
    def microphone():
        from speech_ui import SpeechPanel
        dialog=QDialog(app);dialog.resize(600,440);dialog.setWindowTitle('Микрофонды тексеру')
        box=dialog_header(dialog,'Микрофонды тексеру','Өзіңіз басқаннан кейін ғана жазылады. Бұл тексеру нәтижелерге сақталмайды.','mic')
        panel=SpeechPanel(app,{'word':'','kind':'phrase'},parent=dialog,conversation=True);box.addWidget(panel)
        box.addWidget(button('Жабу',dialog.reject));dialog.finished.connect(panel.cancel_job);dialog.exec()
    body.addWidget(button('Микрофонды тексеру',microphone));body.addStretch();grid.add(sound)
    goal_card,body=card('Күндік мақсат',tone='apricotCard');body.insertWidget(0,Emblem('star',size=68))
    goal=QSpinBox();goal.setRange(1,100);goal.setValue(app.actor['daily_goal']);goal.setSuffix(' қайталау');goal.setAccessibleName('Күндік қайталау мақсаты');body.addWidget(goal);grid.add(goal_card)
    mail,body=card('Пошта және көмек');body.insertWidget(0,Emblem('mail',size=68))
    body.addWidget(button('Поштаны баптау',lambda:app.show_page('profile','mail')))
    body.addWidget(button('AI және дауыс',lambda:app.show_page('profile','services')))
    body.addWidget(button('Қолдануға көмек',app.open_assistant));grid.add(mail)
    status=label('','stateNotice');status.hide();layout.addWidget(status)
    def save():
        def update():
            app.actor=app.db.update_settings(app.actor,theme.currentData(),font.currentData(),goal.value())
            app.db.set_reduced_motion(app.actor,motion.isChecked());app.actor=app.db.current(app.actor)
            prefs.setValue('volume',volume.value());app.update_theme();status.setText('Баптаулар сақталды.');status.show()
        app.attempt(update)
    layout.addWidget(button('Баптауларды сақтау',save,True))
    return widget
