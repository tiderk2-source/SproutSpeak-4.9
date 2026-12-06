from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout,QHBoxLayout,QSizePolicy
from screens import button,column,label,line
from speech_ui import SpeechPanel
from audio_ui import ListenPanel
from design_system import card
from experience import SpeakingOrb
from journey_widgets import AdaptivePair

def practice(app,arg):
    exercise=next((e for e in app.db.visible_exercises(app.actor) if arg and e['id']==arg['id']),None)
    if not exercise:raise ValueError('Жаттығу қолжетімсіз.')
    from quick_practice import current,advance
    session=current(app,exercise)
    widget,layout=column()
    heading=QHBoxLayout();heading.addWidget(button('← Жаттығулар',lambda:app.show_page('library',exercise['letter'])))
    heading.addWidget(label('Сөйлеу студиясы','title'),1);heading.addWidget(button('Тапсырманы түсіндір',lambda:app.open_assistant(exercise)));layout.addLayout(heading)
    if session:layout.addWidget(label(f"Қысқа жаттығу · {session['index']+1} / {len(session['items'])}",'muted'))
    target,left=card(tone='apricotCard')
    from visual_components import SceneBanner
    left.addWidget(SceneBanner('Бүгінгі сөз','',False,80,''))
    orb=SpeakingOrb(exercise['letter'],app.actor.get('reduced_motion',False));orb.setFixedHeight(180);left.addWidget(orb)
    left.addWidget(label(exercise['word'].capitalize(),'hero',True));left.addWidget(label(exercise['instruction'],'muted',True))
    controls,right=card(exercise['word'].capitalize())
    left.setAlignment(Qt.AlignTop);right.setAlignment(Qt.AlignTop)
    right.addWidget(ListenPanel(app,exercise['word'],cloud_allowed=exercise.get('owner_id') is None or app.actor.get('cloud_ai_consent',False),public_sample=exercise.get('owner_id') is None,parent=controls))
    stars=label('☆  ☆  ☆  ☆  ☆','title',True);right.addWidget(stars)
    voice=SpeechPanel(app,exercise,parent=controls);right.addWidget(voice);voice.recording_changed.connect(orb.set_recording)
    result=label('','stateNotice');result.hide();right.addWidget(result)
    def feedback(value):
        n=value['stars'] or 0;stars.setText('  '.join(['★']*n+['☆']*(5-n)))
        result.setVisible(value.get('status')=='scored');result.setText('Әрекет сақталды.')
        if session and value.get('status')=='scored':
            if exercise['id'] not in session['done']:session['done'].append(exercise['id'])
            next_word.setEnabled(True)
    voice.evaluated.connect(feedback)
    from learning_games import WordGame
    game=WordGame(exercise['word'],False,target);game.hide()
    game_toggle=button('Сөзді құрастыру',lambda:None);game_toggle.setObjectName('practiceGameToggle');game_toggle.setCheckable(True)
    game_toggle.setToolTip('Қосымша дайындық: әріптерді ретімен таңдаңыз')
    game_toggle.toggled.connect(game.setVisible)
    game_toggle.toggled.connect(lambda shown:game_toggle.setText('Құрастыруды жабу' if shown else 'Сөзді құрастыру'))
    left.addWidget(game_toggle);left.addWidget(game)
    pair=AdaptivePair(target,controls,(4,6),850);pair.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Maximum)
    layout.addWidget(pair)
    actions=line(button('Дауыссыз дайындық',lambda:app.show_page('manual_practice',exercise)),button('Басқа сөз таңдау',lambda:app.show_page('library')))
    if app.actor['role']!='admin':actions.addWidget(button('Нәтижелерім',lambda:app.show_page('results',app.actor['id'])))
    if session:
        next_word=button('Аяқтау' if session['index']+1==len(session['items']) else 'Келесі сөз →',lambda:advance(app,exercise),True)
        next_word.setObjectName('quickNext');next_word.setEnabled(exercise['id'] in session['done']);right.addStretch();right.addWidget(next_word)
    layout.addLayout(actions);return widget
