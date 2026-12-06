import json
import os
import re
import sys
import tempfile
import traceback
import uuid
from pathlib import Path
from unittest.mock import patch
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

project=Path(sys.argv[1]).resolve()
output=Path(sys.argv[2]).resolve(); output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(project)); os.chdir(project)
os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ['QTWEBENGINE_CHROMIUM_FLAGS']='--disable-gpu --disable-gpu-compositing'
os.environ['QT_QUICK_BACKEND']='software'
from database_config import connection_settings
import psycopg
from psycopg import sql

settings=connection_settings(); original_db=settings['dbname']
test_name='sproutspeak_qa_'+uuid.uuid4().hex[:12]
admin_settings=dict(settings,dbname='postgres')
admin=psycopg.connect(**admin_settings,autocommit=True)
created=False; db=None; window=None; qt=None
checks=[]; qt_errors=[]

def check(condition,name):
    if not condition: raise AssertionError(name)
    checks.append(name)

def denied(callback,name):
    try: callback()
    except ValueError: checks.append(name)
    else: raise AssertionError(name)

try:
    admin.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(test_name))); created=True
    os.environ['POSTGRES_DB']=test_name
    from db import DB
    # Never import an old local SQLite file into the isolated test database.
    original_is_file=Path.is_file
    with patch('db.Path.is_file',lambda path: False if path.name=='soile.db' else original_is_file(path)): db=DB()
    admin_actor=db._public(db.conn.execute("SELECT * FROM users WHERE role='superadmin'").fetchone())
    db.initial_password=None
    initial=db.conn.execute('SELECT count(*) AS n FROM exercises').fetchone()['n']
    from learning_content import migrate_learning
    with db.conn.transaction(): migrate_learning(db.conn)
    check(initial==db.conn.execute('SELECT count(*) AS n FROM exercises').fetchone()['n'],'content migration idempotent')
    check(initial>190,'expanded content installed')
    denied(lambda:db.visible_exercises({'id':None,'role':'guest'}),'guest cannot list exercises')
    import mail_service
    with patch.object(mail_service,'mail_status',return_value={'configured':True,'mode':'smtp'}), \
         patch.object(mail_service,'send_message',return_value={'mode':'smtp','message':'mock only'}) as send:
        challenge=db.begin_registration('sabina_test','OnlyTest987!','Сабина','sabina@example.com')
        denied(lambda:db.authenticate('sabina_test','OnlyTest987!'),'pending registration cannot log in')
        denied(lambda:db.confirm_registration(challenge['challenge_id'],'not-a-code'),'invalid confirmation denied')
        code=re.search(r'\b\d{6}\b',send.call_args.args[2]).group()
        user=db.confirm_registration(challenge['challenge_id'],code)
        check(user['email_verified'],'registration verifies email')
        denied(lambda:db.confirm_registration(challenge['challenge_id'],code),'verification code cannot be reused')
        check(db.authenticate('SABINA@EXAMPLE.COM','OnlyTest987!')['id']==user['id'],'email login works case-insensitively')
    child=db.create_child(user,'Бала'); child=db.activate_child(user,child['id'])
    check(all(e['audience']!='adult' for e in db.visible_exercises(child)),'child catalog excludes adult phrases')
    check(all(e['audience']!='adult' for e in db.search_exercises(child)),'child search excludes adult phrases')
    denied(lambda:db.complete_child_chapter(child,'kids-home'),'unfinished child chapter cannot be claimed')
    for word in ('үй','әже','әке'):
        child_exercise=next(e for e in db.visible_exercises(child) if e['word']==word)
        token=str(uuid.uuid4())
        first=db.save_result(child,child_exercise['id'],child_exercise['repeats'],True,request_id=token)
        second=db.save_result(child,child_exercise['id'],child_exercise['repeats'],True,request_id=token)
        check(first==second,'manual retry is idempotent: '+word)
    db.complete_child_chapter(child,'kids-home')
    check(db.story_progress(child)['kids-home']==3,'child chapter persists')
    other=db._add_user('other_test','OnlyTest987!','user','adult')
    denied(lambda:db.results_for(other,child['id']),'unrelated user cannot read child results')
    therapist=db.create_account(admin_actor,'therapist_test','OnlyTest987!','therapist','adult')
    denied(lambda:db.results_for(therapist,child['id']),'unlinked therapist blocked')
    db.share_with_therapist(user,child['id'],therapist['username'])
    check(len(db.results_for(therapist,child['id']))==3,'linked therapist permitted')
    db.revoke_therapist(user,child['id'],therapist['id'])
    denied(lambda:db.results_for(therapist,child['id']),'revoked therapist blocked')
    exercise=next(e for e in db.visible_exercises(user) if e.get('source_key')=='story:cafe:0')
    request_id=str(uuid.uuid4())
    result={'status':'scored','transcript':exercise['word'],'duration':2,'engine':'qa-synthetic','stars':5}
    db.save_speech(user,exercise['id'],result,request_id)
    db.save_speech(user,exercise['id'],result,request_id)
    check(len(db.speech_for(user,user['id']))==1,'voice save is idempotent')
    denied(lambda:db.advance_story(other,'cafe',0,request_id),'another user cannot reuse story attempt')
    denied(lambda:db.advance_story(user,'cafe',2,request_id),'story cannot jump ahead')
    db.advance_story(user,'cafe',0,request_id)
    db.advance_story(user,'cafe',0,request_id)
    check(db.story_progress(user)['cafe']==1,'story progress saved idempotently')
    from reporting import load_progress_report,export_speech
    rows=load_progress_report(db,user,user['id'])
    export_speech(output/'test-report.csv',rows)
    check((output/'test-report.csv').stat().st_size>0,'report export works')
    from PySide6.QtWidgets import QApplication,QPushButton,QWidget
    from PySide6.QtTest import QTest
    qt=QApplication([])
    from PySide6.QtGui import QFontDatabase,QFont
    for font in ('segoeui.ttf','segoeuib.ttf','seguisym.ttf','seguiemj.ttf'):
        font_path=Path('C:/Windows/Fonts')/font
        if font_path.exists(): QFontDatabase.addApplicationFont(str(font_path))
    qt.setFont(QFont('Segoe UI',11))
    def exception_hook(kind,error,tb):
        details=''.join(traceback.format_exception(kind,error,tb))
        qt_errors.append(details);print(details,file=sys.stderr)
    sys.excepthook=exception_hook
    import main
    with patch.object(main,'DB',return_value=db): window=main.SproutSpeak()
    window.resize(1280,800);window.show(); QTest.qWait(260)
    window.grab().save(str(output/"00-welcome.png"))
    window.show_auth();QTest.qWait(100)
    guest_button=next(b for b in window.findChildren(QPushButton) if b.text()=='Тіркелмей қарау')
    check(guest_button.isVisible(),'guest preview entry is visible')
    window.grab().save(str(output/'01-login.png'))
    from guest_ui import GuestPreview
    from audio_ui import ListenPanel
    from speech_ui import SpeechPanel
    from learning_content import STORIES,CHILD_CHAPTERS
    private_id=db.conn.execute("""INSERT INTO exercises
        (letter,word,title,level,instruction,emoji,repeats,color,grp,owner_id)
        SELECT letter,'жеке сынақ',title,level,instruction,emoji,repeats,color,grp,%s
        FROM exercises LIMIT 1 RETURNING id""",(user['id'],)).fetchone()['id']
    db.conn.commit()
    check(private_id not in {r['id'] for r in db.preview_exercises()},'preview excludes private exercises')
    adult_ids={r['id'] for r in db.conn.execute("SELECT id FROM exercises WHERE audience='adult'")}
    check(not adult_ids.intersection(r['id'] for r in db.preview_exercises('child')),'child preview excludes adult content')
    denied(lambda:db.preview_exercises('invalid'),'invalid preview mode denied')
    def counts():
        return tuple(db.conn.execute('SELECT count(*) AS n FROM '+table).fetchone()['n']
                     for table in ('users','results','speech_attempts','story_progress'))
    before_preview=counts()
    guest_button.click();QTest.qWait(100)
    guest=window.stack.currentWidget()
    check(isinstance(guest,GuestPreview) and window.actor is None,'preview creates no authenticated actor')
    window.grab().save(str(output/'07-guest-adult.png'))
    guest.story(STORIES[0]);QTest.qWait(30)
    guest.catalog();QTest.qWait(30)
    guest.exercise(guest.rows[0]);QTest.qWait(30)
    check(all(not b.isEnabled() for b in guest.findChildren(QPushButton)
              if b.text() in ('Тыңдау','Айту')),'guest exercise controls disabled')
    check(not guest.findChildren(ListenPanel) and not guest.findChildren(SpeechPanel),'preview has no audio or recording panels')
    guest.results();QTest.qWait(30)
    guest.mode_picker.setCurrentIndex(1);QTest.qWait(80)
    window.grab().save(str(output/'08-guest-child.png'))
    guest.chapter(*CHILD_CHAPTERS[0][1:]);QTest.qWait(30)
    guest.catalog();QTest.qWait(30)
    denied(lambda:window.render_page('practice',exercise),'guest cannot enter protected exercise route')
    denied(lambda:db.save_result(None,exercise['id'],1,True),'guest cannot save results')
    check(counts()==before_preview,'preview does not create accounts or write progress')
    next(b for b in guest.findChildren(QPushButton) if b.text()=='Тіркелу' and b.isVisible()).click()
    QTest.qWait(50)
    check(isinstance(window.stack.currentWidget(),main.AuthView) and
          window.stack.currentWidget().current_page=='register','preview registration opens registration form')
    window.show_auth('login');QTest.qWait(30)
    window.resize(860,560);QTest.qWait(100)
    check(not window.findChild(main.AuthView).brand_panel.isVisible(),'compact login hides decorative panel')
    window.grab().save(str(output/'06-compact-login.png'))
    window.resize(1280,800)
    window.enter(user); window.show_page('home');QTest.qWait(260)
    window.grab().save(str(output/'02-adult-home.png'))
    routes=[('library',None),('practice',exercise),('story','cafe'),('manual_practice',exercise),
            ('results',user['id']),('profile',None),('analytics',None),('history',None),('settings',None),('manage',None),('form',None)]
    for route,arg in routes:
        window.render_page(route,arg);QTest.qWait(210)
        checks.append('adult screen '+route)
        if route=='story':window.grab().save(str(output/'03-adult-story.png'))
    window.start_child(child['id']);QTest.qWait(260)
    window.grab().save(str(output/'04-child-home.png'))
    for route in ('library','practice','results'):
        item=db.visible_exercises(child)[0] if route=='practice' else None
        window.render_page(route,item);QTest.qWait(220)
        checks.append('child screen '+route)
        if route=='practice':window.grab().save(str(output/'05-child-practice.png'))
    from assistant_ui import AssistantDialog
    dialog=AssistantDialog(window);dialog.show();QTest.qWait(100)
    check(not hasattr(dialog,'consent'),'child assistant has no open cloud chat');dialog.reject()
    window.enter(user)
    dialog=AssistantDialog(window,exercise);dialog.show();QTest.qWait(100)
    check(hasattr(dialog,'consent'),'adult assistant has explicit cloud consent')
    dialog.suggest();check(bool(dialog.suggested),'context helper recommends an available exercise')
    dialog.consent.setChecked(True)
    with patch('cloud_services.configuration',return_value={'has_openai_key':True,'model':'test'}), \
         patch('cloud_services.tutor_answer',return_value='Қала — адамдар тұратын елді мекен.'):
        dialog.input.setText('Қала сөзін түсіндір');dialog.send()
        for _ in range(30):
            QTest.qWait(50)
            if dialog.job is None:break
        check(len(dialog.history)==2,'assistant request and response UI complete with mocked provider')
        check('Қала' in dialog.transcript.toPlainText(),'assistant renders plain text reply')
    dialog.reject()
    from web_journey import WebJourneyBoard as RouteStrip, WebJourneyBoard as SceneArt
    from web_review import ready,js,select,launch
    from PySide6.QtWidgets import QScrollArea
    window.enter(user);window.render_page('home');QTest.qWait(250)
    route=window.findChild(RouteStrip)
    ready(route);select(route,3)
    check(route.current==3 and js(route,'document.querySelectorAll("[aria-pressed=true]").length')==1,'story map has exactly one selected destination')
    launch(route)
    QTest.qWait(240)
    check(window.page=='story_intro' and window.arg=='meet','map opens the selected mission brief')
    next(b for b in window.findChildren(QPushButton) if b.text()=='Жаттығуды бастау →' and b.isVisible()).click();QTest.qWait(220)
    check(window.page=='story' and window.arg=='meet','map launches the selected real story')
    check(not next(b for b in window.findChildren(QPushButton) if b.text()=='Келесі реплика →' and b.isVisible()).isEnabled(),'redesigned dialogue still requires a saved voice attempt')
    for route_name in ('home','library','results'):
        window.render_page(route_name);QTest.qWait(240)
        window.grab().save(str(output/('adult-'+route_name+'.png')))
    window.render_page('home');QTest.qWait(220)
    art=window.findChild(SceneArt)
    ready(art);art.set_reduced(False);QTest.qWait(80)
    check(not art.bridge.payload['suspended'],'visible scene animation is allowed')
    art.set_reduced(True);QTest.qWait(80)
    check(js(art,'getComputedStyle(document.querySelector(".sparkles i")).animationName')=='none','reduced motion stops scene animation')
    art.set_reduced(False);art.hide();check(art.bridge.payload['suspended'],'hidden scene animation stops')
    window.resize(760,600);window.render_page('home');QTest.qWait(280)
    check(window.width()==760,'adult home fits compact desktop width')
    check(all(a.horizontalScrollBar().maximum()==0 for a in window.findChildren(QScrollArea) if a.isVisible()),'adult home has no horizontal scrolling at 760px')
    compact=window.findChild(RouteStrip);ready(compact)
    check(js(compact,'document.documentElement.scrollWidth <= innerWidth'),'adult scene fits compact width')
    window.grab().save(str(output/'adult-compact.png'))
    window.resize(1280,800);window.start_child(child['id']);QTest.qWait(240)
    route=window.findChild(RouteStrip);ready(route);select(route,2)
    child_world=window.findChild(main.child_ui.ChildWorld)
    check(child_world.chapter[0]=='kids-fruit','child map selects real chapter')
    launch(route)
    QTest.qWait(240)
    check(window.page=='chapter','child map opens chapter path')
    next(b for b in window.findChildren(QPushButton) if b.text()=='Жолға шығайық!' and b.isVisible()).click();QTest.qWait(220)
    check(window.page=='intro','chapter opens the game introduction')
    next(b for b in window.findChildren(QPushButton) if b.text()=='Бастайық!' and b.isVisible()).click();QTest.qWait(220)
    check(window.page=='practice' and window.child_session['chapter']=='kids-fruit','child map play creates the selected three-word session')
    check(len(window.child_session['ids'])==3,'child journey still has three words per stop')
    for route_name in ('home','library','results'):
        window.render_page(route_name);QTest.qWait(240)
        window.grab().save(str(output/('child-'+route_name+'.png')))
    window.resize(760,600);window.render_page('home');QTest.qWait(280)
    check(window.width()==760,'child home fits compact desktop width')
    check(all(a.horizontalScrollBar().maximum()==0 for a in window.findChildren(QScrollArea) if a.isVisible()),'child home has no horizontal scrolling at 760px')
    window.grab().save(str(output/'child-compact.png'))
    window.resize(1280,800)
    window.enter(admin_actor);window.render_page('profile');QTest.qWait(230)
    checks.append('admin service settings screen')
    from design_review import review
    screen_count=review(window,db,user,child,therapist,admin_actor,other,output,check,denied)
    # Exercise the bounded recognition worker with silence, without a microphone.
    import wave
    from speech_ui import Recognition
    with tempfile.NamedTemporaryFile(suffix='.wav',delete=False) as temp: silence=Path(temp.name)
    with wave.open(str(silence),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000);f.writeframes(b'\0'*32000)
    replies=[];errors=[]
    worker=Recognition(str(silence),'қала',window)
    worker.ready.connect(replies.append);worker.failed.connect(errors.append);worker.start()
    for _ in range(300):
        QTest.qWait(100)
        if not worker.isRunning():break
    if worker.isRunning():worker.requestInterruption();worker.wait(5000)
    QTest.qWait(100)
    check(not errors and bool(replies) and replies[0]['status']=='silent','silence handled by cancellable process')
    check(not silence.exists(),'recognition temporary audio deleted')
    check(not qt_errors,'no Qt callback exceptions')
    print(json.dumps({'status':'passed','checks':len(checks),'exercise_count':initial},ensure_ascii=True))
    (output/'validation.json').write_text(json.dumps({'checks':checks,'exercise_count':initial,'qt_errors':qt_errors},ensure_ascii=False,indent=2),encoding='utf-8')
finally:
    if window:
        window.close()
        if qt:qt.processEvents()
    if db:db.conn.close()
    if created:
        assert test_name.startswith('sproutspeak_qa_') and test_name!=original_db
        admin.execute(sql.SQL('DROP DATABASE {}').format(sql.Identifier(test_name)))
    admin.close()
