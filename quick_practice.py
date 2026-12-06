"""Small adult practice sessions using the existing scoped recommendation engine."""
from datetime import date
from learning_analytics import analyze_profile,load_profile_history,event_day

def planned_exercises(exercises,plan):
    ids={e['id'] for e in plan.get('assignments',[])}
    sounds={str(s).casefold() for s in plan.get('sounds',[])}
    return [e for e in exercises if e['id'] in ids or str(e.get('letter','')).casefold() in sounds]

def daily_words(voice,manual,today=None):
    today=today or date.today();done=set()
    for row in voice:
        if event_day(row)==today and row.get('status')=='scored':
            done.add((row.get('exercise_id'),str(row.get('expected','')).strip().casefold()))
    for row in manual:
        if event_day(row)==today and row.get('finished'):
            done.add((row.get('exercise_id'),str(row.get('word','')).strip().casefold()))
    return len(done)

def select_words(history,count=3):
    history=dict(history);history['exercises']=[e for e in history['exercises'] if e.get('kind','word')=='word']
    ranked=analyze_profile(history,days=None)['ranked']
    lookup={e['id']:e for e in history['exercises']}
    return [lookup[r['exercise_id']] for r in ranked[:count]]

def current(app,exercise):
    session=getattr(app,'_quick_session',None)
    if not session or session['owner']!=app.actor['id']:return None
    index=session['index']
    if index>=len(session['items']) or session['items'][index]['id']!=exercise['id']:return None
    return session

def start(app):
    def begin():
        actor=app.db._require(app.actor,'save_results')
        if actor['mode']!='adult':raise ValueError('Бұл бөлім ересектерге арналған.')
        items=select_words(load_profile_history(app.db,actor))
        if not items:raise ValueError('Жаттығуға сөз табылмады.')
        app._quick_session={'owner':actor['id'],'items':items,'index':0,'done':[]}
        app.show_page('practice',items[0])
    app.attempt(begin)

def advance(app,exercise):
    session=current(app,exercise)
    if not session or exercise['id'] not in session['done']:return
    if session['index']+1<len(session['items']):
        session['index']+=1
        app.show_page('practice',session['items'][session['index']]);return
    from PySide6.QtWidgets import QDialog,QVBoxLayout
    from screens import label,button
    from design_system import Emblem
    from PySide6.QtCore import Qt
    dialog=QDialog(app);dialog.setWindowTitle('Қысқа жаттығу аяқталды');dialog.resize(460,340)
    box=QVBoxLayout(dialog);box.setContentsMargins(26,24,26,24)
    box.addWidget(Emblem('star',size=80),0,Qt.AlignHCenter)
    box.addWidget(label('Бүгін тағы бір қадам!','title'))
    box.addWidget(label(' · '.join(e['word'].capitalize() for e in session['items'])))
    box.addWidget(label(f"{len(session['done'])} сөз жаттықтырылды. Нәтижелер сақталды.",'muted'))
    close=button('Саяхатқа оралу',dialog.accept,True);box.addWidget(close)
    app._quick_session=None
    dialog.exec();app.show_page('home')
