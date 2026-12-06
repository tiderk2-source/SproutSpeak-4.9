"""Integration review in a disposable PostgreSQL database; never seeds real progress."""
import os,sys,json,uuid,traceback
from pathlib import Path
from unittest.mock import patch
import psycopg
from psycopg import sql
from database_config import connection_settings
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu --disable-gpu-compositing')
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
settings=connection_settings();original=settings['dbname'];name='sproutspeak_qa_branch_'+uuid.uuid4().hex[:10]
admin=psycopg.connect(**dict(settings,dbname='postgres'),autocommit=True)
db=None;window=None;created=False;checks=[];errors=[]
def check(ok,title):
    if not ok:raise AssertionError(title)
    checks.append(title)
def denied(fn,title):
    try:fn()
    except ValueError:checks.append(title)
    else:raise AssertionError(title)
try:
    admin.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)));created=True;os.environ['POSTGRES_DB']=name
    from db import DB
    actual_is_file=Path.is_file
    with patch('db.Path.is_file',lambda p:False if p.name=='soile.db' else actual_is_file(p)):db=DB()
    db.initial_password=None
    from learning_content import migrate_learning,CHILD_CHAPTERS
    from story_branches import BRANCHES,source_key
    from world_rewards import REWARDS,unlocked
    count=db.conn.execute('SELECT COUNT(*) AS n FROM exercises').fetchone()['n']
    with db.conn.transaction():migrate_learning(db.conn)
    check(count==db.conn.execute('SELECT COUNT(*) AS n FROM exercises').fetchone()['n'],'migration idempotent')
    check(db.conn.execute("SELECT COUNT(*) AS n FROM exercises WHERE source_key LIKE 'branch-v1:%'").fetchone()['n']==9,'nine new branch phrases installed')
    user=db._add_user('branch_test','ReviewOnly987!','user','adult')
    other=db._add_user('other_branch','ReviewOnly987!','user','adult')
    child=db.create_child(user,'Тест бала');child=db.activate_child(user,child['id'])
    denied(lambda:db.branch_story(child,'cafe'),'child cannot create adult story run')
    denied(lambda:db.branch_story(None,'cafe'),'guest cannot create story run')
    check(not any(e.get('source_key','').startswith('branch-v1:') for e in db.visible_exercises(child) if e.get('source_key')),'children cannot see branch phrases')
    from PySide6.QtWidgets import QApplication,QPushButton,QScrollArea
    from PySide6.QtCore import QEventLoop,QTimer
    from PySide6.QtTest import QTest
    from main import SproutSpeak
    from web_journey import WebJourneyBoard
    from web_review import ready,js
    from speech_ui import SpeechPanel
    qt=QApplication([])
    from PySide6.QtGui import QFontDatabase
    for font in ('segoeui.ttf','segoeuib.ttf','seguisym.ttf','seguiemj.ttf'):
        QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+font)
    def report_error(t,v,tb):
        message=''.join(traceback.format_exception(t,v,tb));errors.append(message);print(message,file=sys.stderr)
    sys.excepthook=report_error
    with patch('main.DB',return_value=db):window=SproutSpeak()
    window.resize(1280,850);window.show();window.enter(user);window.adult_workspace='self'
    def settle():
        for b in window.findChildren(WebJourneyBoard):
            if b.isVisible():ready(b)
        loop=QEventLoop();QTimer.singleShot(550,loop.quit);loop.exec()
    def capture(filename):settle();check(window.grab().save(str(out/filename)),'capture '+filename)
    def exercise(key,choice,step):
        return next(e for e in db.visible_exercises(user) if e.get('source_key')==source_key(key,choice,step))
    def save_attempt(e,who=user,status='scored'):
        token=str(uuid.uuid4());db.save_speech(who,e['id'],{'status':status,'transcript':e['word'],'duration':2,'engine':'qa-synthetic'},token);return token
    for key,branch in BRANCHES.items():
        for choice in branch['options']:
            prior=save_attempt(exercise(key,choice,0));run=db.branch_story(user,key,restart=True)
            denied(lambda:db.choose_story_route(user,key,run['run_id'],choice),'cannot choose before greeting '+key+choice)
            denied(lambda:db.advance_branch_story(user,key,run['run_id'],0,prior),'old recording rejected '+key+choice)
            silent=save_attempt(exercise(key,choice,0),status='silent')
            denied(lambda:db.advance_branch_story(user,key,run['run_id'],0,silent),'silence cannot unlock choice '+key+choice)
            first=save_attempt(exercise(key,choice,0))
            denied(lambda:db.advance_branch_story(other,key,run['run_id'],0,first),'other account cannot claim attempt '+key+choice)
            run=db.advance_branch_story(user,key,run['run_id'],0,first)
            check(db.advance_branch_story(user,key,run['run_id'],0,first)['step']==1,'advance retry idempotent '+key+choice)
            if choice!=branch['default']:
                window.show_page('story',key);capture(key+'-choices.png')
            denied(lambda:db.choose_story_route(user,key,run['run_id'],'invalid'),'unknown choice rejected '+key+choice)
            run=db.choose_story_route(user,key,run['run_id'],choice)
            second=DB()
            try:restored=second.branch_story(user,key);check(restored['choice_key']==choice and restored['step']==1 and restored['run_id']==run['run_id'],'choice persists on reconnect '+key+choice)
            finally:second.conn.close()
            different=next(c for c in branch['options'] if c!=choice)
            denied(lambda:db.choose_story_route(user,key,run['run_id'],different),'chosen route cannot silently change '+key+choice)
            wrong=save_attempt(exercise(key,different,1))
            denied(lambda:db.advance_branch_story(user,key,run['run_id'],1,wrong),'wrong branch attempt rejected '+key+choice)
            window.show_page('story',key);capture(key+'-'+choice+'.png')
            for step in range(1,4):
                token=save_attempt(exercise(key,choice,step))
                if step==1:denied(lambda:db.advance_branch_story(user,key,run['run_id'],3,token),'cannot jump to ending '+key+choice)
                run=db.advance_branch_story(user,key,run['run_id'],step,token)
            check(run['step']==4 and db.story_progress(user)[key]==4,'route completed '+key+choice)
            window.show_page('story',key);capture(key+'-'+choice+'-end.png')
            old_run=run['run_id'];db.branch_story(user,key,restart=True)
            denied(lambda:db.advance_branch_story(user,key,old_run,3,token),'old run invalidated after replay '+key+choice)
    # Real widget signals must also pass through persisted attempts and the choice gate.
    db.branch_story(user,'cafe',restart=True);window.show_page('story','cafe');settle()
    for step in range(4):
        if step==1:
            picks=[b for b in window.findChildren(QPushButton,'branchChoice_coffee') if b.isVisible()]
            check(bool(picks),'choice gate visible after first spoken line');picks[0].click();settle()
        next_button=next(b for b in window.findChildren(QPushButton,'branchNext') if b.isVisible())
        check(not next_button.isEnabled(),'UI cannot skip speech '+str(step))
        voice=next(v for v in window.findChildren(SpeechPanel) if v.isVisible())
        voice.request_id=str(uuid.uuid4());voice.received({'status':'scored','transcript':voice.exercise['word'],'duration':2,'engine':'qa-synthetic','stars':4})
        check(next_button.isEnabled(),'saved callback enables next '+str(step));next_button.click();settle()
    check(db.branch_story(user,'cafe')['step']==4,'UI completed coffee route')
    for width in (760,1280):
        window.resize(width,850);window.show_page('story','shop');settle()
        check(window.width()==width,'branch screen respects window '+str(width))
        check(all(a.horizontalScrollBar().maximum()==0 for a in window.findChildren(QScrollArea) if a.isVisible()),'no horizontal scroll '+str(width))
    window.resize(1280,850);window.start_child(child['id']);capture('world-0.png')
    for index,chapter in enumerate(CHILD_CHAPTERS,1):
        denied(lambda:db.complete_child_chapter(child,chapter[0]),'unearned chapter rejected '+chapter[0])
        rows=[]
        for word in chapter[3]:
            e=next(e for e in db.visible_exercises(child) if e['word'].casefold()==word);rows.append(e)
            db.save_result(child,e['id'],e['repeats'],True,request_id=str(uuid.uuid4()))
        db.complete_child_chapter(child,chapter[0]);db.complete_child_chapter(child,chapter[0])
        check(len(unlocked(db.story_progress(child)))==index,'exactly one new reward '+chapter[0])
        window.show_page('home');settle();board=next(b for b in window.findChildren(WebJourneyBoard) if b.isVisible())
        check(js(board,'document.querySelectorAll(".world-gift:not([hidden])").length')==index,'persisted world rendered '+chapter[0]);capture('world-'+str(index)+'.png')
    other_child=db.create_child(user,'Екінші бала');other_child=db.activate_child(user,other_child['id'])
    check(not unlocked(db.story_progress(other_child)),'child rewards stay per profile')
    window.child_session={'ids':[e['id'] for e in rows],'done':[e['id'] for e in rows],'chapter':'kids-picnic','new_world_reward':True}
    from child_ui import ChildWorld
    world=next(w for w in window.findChildren(ChildWorld) if w.isVisible());world.session_end();capture('world-reward.png')
    check(not errors,'no Qt callback exceptions')
    (out/'validation.json').write_text(json.dumps({'passed':len(checks),'checks':checks,'qt_errors':errors},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'passed':len(checks),'routes':6,'world_stages':7}))
finally:
    if window:window.close();qt.processEvents()
    if db:db.conn.close()
    if created:
        assert name.startswith('sproutspeak_qa_branch_') and name!=original
        admin.execute(sql.SQL('DROP DATABASE {}').format(sql.Identifier(name)))
    admin.close()
