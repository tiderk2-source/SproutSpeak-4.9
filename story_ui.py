from ui_help import help_hint, InfoButton
import math
from PySide6.QtCore import Qt, QRectF, QPointF, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QFrame, QProgressBar, QSizePolicy
from learning_content import STORIES, story_by_id
from screens import column, label, button


from journey_widgets import SceneArt, AdaptivePair, RouteStrip


class CityArt(SceneArt):
    def __init__(self, reduced=True, parent=None):
        super().__init__('adult', reduced, parent)


def home(app,arg=None):
    from web_journey import WebJourneyBoard as JourneyBoard
    actor=app.db.current(app.actor);progress=app.db.story_progress(actor)
    progress.update(app.db.branch_progress(actor))
    name=(actor.get('full_name') or actor['username']).split()[0]
    widget,layout=column('Сәлем, %s. Жаңа әңгіме бастайық.'%name);layout.setSpacing(10)
    initial=next((i for i,s in enumerate(STORIES) if progress.get(s[0],0)<len(s[4])),0)
    top=QHBoxLayout();top.addStretch(1)
    from quick_practice import start
    top.addWidget(button('Бүгінгі 3 сөз',lambda:start(app),True))
    top.addWidget(button('Барлық оқиғалар →',lambda:app.show_page('story_map')));layout.addLayout(top)
    board=JourneyBoard(STORIES,progress,initial,False,reduced=actor.get('reduced_motion',False))
    board.activated.connect(lambda i:app.show_page('story_intro',STORIES[i][0]));layout.addWidget(board,1)
    actions=QHBoxLayout();actions.addWidget(label('%s / %s оқиға аяқталды'%(sum(progress.get(s[0],0)>=len(s[4]) for s in STORIES),len(STORIES)),'muted'),1)
    actions.addWidget(button('Еркін жаттығу →',lambda:app.show_page('library')))
    actions.addWidget(button('Менің нәтижелерім →',lambda:app.show_page('results',actor['id'])));layout.addLayout(actions)
    return widget


def introduction(app,key):
    actor=app.db._require(app.actor,'save_results');data=story_by_id(key)
    if not data or actor['mode']!='adult':raise ValueError('Оқиға қолжетімсіз.')
    from design_system import card
    from story_scene import StoryMoment
    widget,layout=column()
    heading=QHBoxLayout();heading.addWidget(button('← Саяхат',lambda:app.show_page('home')))
    heading.addWidget(label(data[1],'title'),3);layout.addLayout(heading)
    art=StoryMoment(data[3],data[2],0,len(data[4]))
    brief,box=card('Әңгімені бастайық','','tintCard')
    box.addWidget(label(data[4][0][1],'sceneTitle'))
    from story_branches import BRANCHES
    if key in BRANCHES:box.addWidget(label('Екі жауап жолы · таңдау сізде','eyebrow'))
    box.addWidget(help_hint('Үлгіні тыңдаңыз, репликаны айтыңыз, содан кейін келесі қадамға өтіңіз.','Қалай өтеміз?'))
    box.addWidget(button('Жаттығуды бастау →',lambda:app.show_page('story',key),True))
    layout.addWidget(AdaptivePair(art,brief));return widget



def story(app, key):
    from story_branches import BRANCHES
    if key in BRANCHES:
        from branch_story_ui import story as branching_story
        return branching_story(app,key)
    actor=app.db._require(app.actor,'save_results')
    data=story_by_id(key)
    if not data or actor['mode']!='adult':
        raise ValueError('Оқиға қолжетімсіз.')
    widget,layout=column()
    layout.setSpacing(12)
    heading=QHBoxLayout(); heading.addWidget(button('← Саяхат',lambda:app.show_page('home')))
    heading.addWidget(label(data[1],'title'),3); layout.addLayout(heading)
    completed=app.db.story_progress(actor).get(key,0)
    state={'step':completed if completed<len(data[4]) else 0,'attempt':None}
    holder=QWidget(); body=QVBoxLayout(holder); body.setContentsMargins(0,0,0,0);body.setAlignment(Qt.AlignTop);layout.addWidget(holder)
    holder.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Maximum)
    def show_step():
        from screens import grid_clear
        from speech_ui import SpeechPanel
        from audio_ui import ListenPanel
        grid_clear(body)
        step=state['step']; cue,phrase,letter=data[4][step]
        exercise=next((e for e in app.db.visible_exercises(actor) if e.get('source_key')=='story:'+key+':'+str(step)),None)
        if not exercise:
            body.addWidget(label('Оқиға материалы өзгерген. Әкімшіге хабарласыңыз.')); return
        phrase = exercise['word']; cue = exercise.get('instruction') or cue
        from story_scene import StoryMoment
        context=QWidget(); context_box=QVBoxLayout(context);context_box.setContentsMargins(0,0,0,0);context_box.setSpacing(12)
        art=StoryMoment(data[3],cue,step,len(data[4]),context)
        context_box.addWidget(art)
        from learning_games import WordGame
        game_toggle=button('Сөздерді құрастыру',lambda:None)
        game_toggle.setCheckable(True);game_toggle.setObjectName('storyGameToggle')
        game_toggle.setToolTip('Қосымша жаттығу: сөздерді ретімен орналастыру')
        context_box.addWidget(game_toggle)
        game=WordGame(phrase,False,context);game.hide();context_box.addWidget(game)
        game_toggle.toggled.connect(game.setVisible)
        game_toggle.toggled.connect(lambda shown:game_toggle.setText('Құрастыруды жабу' if shown else 'Сөздерді құрастыру'))
        context_box.addStretch()
        card=QFrame(); card.setObjectName('dialogueCard'); box=QVBoxLayout(card)
        box.setContentsMargins(24,22,24,22);box.setSpacing(16);box.setAlignment(Qt.AlignTop)
        prompt_head=QHBoxLayout();prompt_head.addWidget(label('Сіздің жауабыңыз','muted'),1)
        prompt_head.addWidget(InfoButton('Үлгіні тыңдап, микрофонды қосыңыз. Репликаны айтқан соң тоқтатыңыз. Нәтиже сақталғанда келесі қадам ашылады. Сөз құрастыру — қосымша жаттығу.','Қалай жалғастырамын?'))
        box.addLayout(prompt_head)
        box.addWidget(label(phrase,'sceneTitle'))
        box.addWidget(ListenPanel(app,phrase,parent=card,public_sample=True))
        voice=SpeechPanel(app,exercise,parent=card);voice.status.setText('');voice.status.setStyleSheet('background:transparent;border:0;padding:0;min-height:0;');box.addWidget(voice)
        pair=AdaptivePair(context,card,ratio=(4,6),breakpoint=850)
        pair.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Maximum);body.addWidget(pair)
        status=label('','muted');status.hide();body.addWidget(status)
        actions=QHBoxLayout(); body.addLayout(actions)
        next_button=button('Оқиғаны аяқтау' if step+1==len(data[4]) else 'Келесі реплика →',advance,True)
        next_button.setEnabled(False); actions.addWidget(next_button,2)
        def evaluated(result):
            if result['status']=='scored':
                state['attempt']=voice.request_id
                status.setText('✓ Сақталды.');status.show()
                next_button.setEnabled(True)
        voice.evaluated.connect(evaluated)
        actions.addWidget(button('Көмекшіге сұрақ',lambda: app.open_assistant(exercise, data[1])))
    def advance():
        def save():
            app.db.advance_story(actor,key,state['step'],state['attempt'])
            state['step']+=1; state['attempt']=None
            if state['step']==len(data[4]):
                from screens import grid_clear
                grid_clear(body)
                from design_system import card,Emblem
                result,box=card('Бір қадам алға!','Оқиғадағы төрт репликаны жаттықтырдыңыз.','tintCard')
                box.addWidget(Emblem('star',size=100),0,Qt.AlignHCenter)
                for index,(cue,phrase,letter) in enumerate(data[4],1):box.addWidget(label('%s.  %s'%(index,phrase)))
                box.addWidget(help_hint('Бұл — жаттығу барысы, дыбыстың айтылуын медициналық бағалау емес.','Нәтиже туралы'))
                next_data=STORIES[(STORIES.index(data)+1)%len(STORIES)]
                box.addWidget(button('Келесі оқиға →',lambda:app.show_page('story_intro',next_data[0]),True))
                box.addWidget(button('Қайталау',lambda:app.show_page('story',key)))
                body.addWidget(AdaptivePair(CityArt(actor.get('reduced_motion',False)),result))
                body.addWidget(button('Нәтижелерім',lambda:app.show_page('results',actor['id'])))
            else:
                show_step()
        app.attempt(save)
    show_step()
    return widget


def map_page(app,arg=None):
    from design_system import CardGrid,card,Emblem
    from experience import ScenePoster
    actor=app.db._require(app.actor,'save_results')
    if actor['mode']!='adult':raise ValueError('Бұл бөлім ересектерге арналған.')
    widget,layout=column('Сюжет картасы')
    progress=app.db.story_progress(actor);progress.update(app.db.branch_progress(actor));grid=CardGrid(3);layout.addWidget(grid)
    for index,(key,title,goal,icon,tasks) in enumerate(STORIES):
        tile,body=card(title,goal,'tintCard' if progress.get(key,0)<4 else 'softCard')
        body.insertWidget(0,label('%02d  ·  %s / %s реплика'%(index+1,min(4,progress.get(key,0)),len(tasks)),'eyebrow'))
        poster=ScenePoster(index);poster.setFixedHeight(150);body.insertWidget(1,poster)
        body.addWidget(button('Оқиғаға кіру →',lambda k=key:app.show_page('story_intro',k),True));grid.add(tile)
    return widget
