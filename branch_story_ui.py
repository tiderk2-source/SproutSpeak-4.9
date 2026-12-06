from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QSizePolicy
from screens import column,label,button,grid_clear
from design_system import card,Emblem,ask
from journey_widgets import AdaptivePair
from story_scene import StoryMoment
from story_branches import BRANCHES,option,source_key
from learning_content import story_by_id
from ui_help import InfoButton
from speech_ui import SpeechPanel
from audio_ui import ListenPanel


def story(app,key):
    actor=app.db._require(app.actor,'save_results');data=story_by_id(key)
    state=app.db.branch_story(actor,key);state['attempt']=None
    widget,layout=column();layout.setSpacing(12)
    header=QHBoxLayout();header.addWidget(button('← Саяхат',lambda:app.show_page('home')))
    header.addWidget(label(data[1],'title'),1)
    header.addWidget(InfoButton('Бірінші репликадан кейін екі жолдың бірін таңдаңыз. Әңгіме таңдауыңызға қарай өзгереді. Келесі қадам тек дауыс нәтижесі сақталғанда ашылады. Оқиғаны жауып, кейін осы қадамнан жалғастыруға болады.','Таңдауы бар оқиға'))
    layout.addLayout(header)
    holder=QWidget();body=QVBoxLayout(holder);body.setContentsMargins(0,0,0,0);body.setAlignment(Qt.AlignTop)
    holder.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Maximum);layout.addWidget(holder)

    def update(row):
        state.clear();state.update(row);state['attempt']=None;draw()

    def restart():
        if state['step']<4 and not ask(widget,'Басқа жолмен бастаймыз ба?','Сақталған нәтижелеріңіз қалады. Осы оқиғаны бірінші репликадан бастайсыз.','Қайта бастау'):return
        app.attempt(lambda:update(app.db.branch_story(actor,key,restart=True)))

    def choose(choice):
        app.attempt(lambda:update(app.db.choose_story_route(actor,key,state['run_id'],choice)))

    def advance():
        app.attempt(lambda:update(app.db.advance_branch_story(actor,key,state['run_id'],state['step'],state['attempt'])))

    def draw():
        app.stop_audio()
        for voice in holder.findChildren(SpeechPanel):voice.cancel_job()
        grid_clear(body)
        step=state['step'];selected=option(key,state['choice_key'])
        if step==4:
            result,box=card('Әңгіме аяқталды',selected['ending'],'tintCard')
            box.addWidget(Emblem('star',size=90),0,Qt.AlignHCenter)
            box.addWidget(label('Сіздің жолыңыз · '+selected['title'],'eyebrow'))
            box.addWidget(label('4 реплика жаттықтырылды.','muted'))
            box.addWidget(button('Басқа жолмен өту',restart,True))
            box.addWidget(button('Саяхатқа оралу',lambda:app.show_page('home')))
            body.addWidget(AdaptivePair(StoryMoment(selected['icon'],selected['title'],3,4),result,(4,6),850))
            return
        if step==1 and selected is None:
            choices,box=card(BRANCHES[key]['question'],'','tintCard')
            for value,details in BRANCHES[key]['options'].items():
                pick=button(details['icon']+'  '+details['title'],lambda v=value:choose(v),True)
                pick.setObjectName('branchChoice_'+value);pick.setMinimumHeight(64)
                pick.setStyleSheet('QPushButton{background:#285D65;color:#FFF8E8;border:2px solid #285D65;border-radius:18px;padding:12px;font-size:21px;font-weight:600;} QPushButton:hover{background:#36747B;} QPushButton:focus{border-color:#DCB275;}')
                pick.setAccessibleDescription(details['detail']);box.addWidget(pick)
                box.addWidget(label(details['detail'],'muted'))
            scene=StoryMoment(data[3],'Әңгімені жалғастырайық.',1,4)
            body.addWidget(AdaptivePair(scene,choices,(4,6),850));return
        choice=state['choice_key'] or BRANCHES[key]['default']
        details=option(key,choice)
        exercise=next((e for e in app.db.visible_exercises(actor) if e.get('source_key')==source_key(key,choice,step)),None)
        if not exercise:
            body.addWidget(label('Оқиға материалы қолжетімсіз. Әкімшіге хабарласыңыз.','stateNotice'))
            body.addWidget(button('Саяхатқа оралу',lambda:app.show_page('home')));return
        context=QWidget();left=QVBoxLayout(context);left.setContentsMargins(0,0,0,0);left.setSpacing(12)
        left.addWidget(StoryMoment(details['icon'],exercise['instruction'],step,4))
        partner,bubble=card('Сұхбаттасушы',details['partner'][step],'tintCard')
        partner.setObjectName('branchPartner')
        listen_partner=ListenPanel(app,details['partner'][step],parent=partner,public_sample=True)
        listen_partner.listen.setText('Сұрақты тыңдау');listen_partner.slow.hide();listen_partner.stop_button.hide()
        bubble.addWidget(listen_partner);left.addWidget(partner);left.addStretch()
        response,right=card('Сіздің жауабыңыз','','dialogueCard')
        right.setAlignment(Qt.AlignTop)
        answer=label(exercise['word'],'sceneTitle');answer.setObjectName('branchAnswer')
        answer.setStyleSheet('font-size:30px;font-weight:650;');right.addWidget(answer)
        right.addWidget(ListenPanel(app,exercise['word'],parent=response,public_sample=exercise.get('owner_id') is None))
        voice=SpeechPanel(app,exercise,parent=response);voice.status.setText('');right.addWidget(voice)
        from learning_games import WordGame
        toggle=button('Сөздерді құрастыру',lambda:None);toggle.setCheckable(True);toggle.setObjectName('storyGameToggle')
        game=WordGame(exercise['word'],False,response);game.hide();toggle.toggled.connect(game.setVisible)
        right.addWidget(toggle);right.addWidget(game)
        next_button=button('Оқиғаны аяқтау' if step==3 else 'Жауап жолын таңдау →' if step==0 else 'Келесі реплика →',advance,True)
        next_button.setObjectName('branchNext');next_button.setEnabled(False);right.addWidget(next_button)
        run_id=state['run_id']
        def evaluated(result):
            if state['run_id']==run_id and state['step']==step and result.get('status')=='scored':
                state['attempt']=voice.request_id;next_button.setEnabled(True)
        voice.evaluated.connect(evaluated)
        pair=AdaptivePair(context,response,(4,6),850);pair.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Maximum);body.addWidget(pair)
        footer=QHBoxLayout();footer.addWidget(button('Көмекшіге сұрақ',lambda:app.open_assistant(exercise,data[1])))
        footer.addStretch();footer.addWidget(button('Қайта бастау',restart));body.addLayout(footer)
    draw();return widget
