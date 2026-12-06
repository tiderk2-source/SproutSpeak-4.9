"""Isolated visual review; called with validate_design's disposable database."""
import html
import json
import uuid
from unittest.mock import patch, MagicMock
from PySide6.QtCore import Qt,QEventLoop,QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QPushButton, QTabWidget, QScrollArea, QTextBrowser


def review(window, db, user, child, therapist, admin_actor, other, output, check, denied):
    from child_ui import ChildWorld
    from speech_ui import SpeechPanel
    from analytics_ui import AnalyticsView
    import screens, family_ui, workspace_ui, reporting, account_ui
    from web_journey import WebJourneyBoard as JourneyBoard
    from web_review import ready,js,select,visible_scenes
    dest=output/'screens';dest.mkdir(exist_ok=True)
    entries=[]

    def capture(number,title,widget=None,note=''):
        widget=widget or window
        QTest.qWait(230)
        for scene in visible_scenes(widget):ready(scene)
        settled=QEventLoop();QTimer.singleShot(650,settled.quit);settled.exec()
        filename=f'{number:02d}.png'
        check(widget.grab().save(str(dest/filename)),f'visual {number:02d}: {title}')
        entry={'id':number,'title':title,'image':'screens/'+filename,'note':note}
        if widget is window:
            areas=[a for a in window.findChildren(QScrollArea) if a.isVisible() and a.verticalScrollBar().maximum()>50]
            if areas:
                area=max(areas,key=lambda a:a.width())
                content=area.widget()
                full=f'{number:02d}-content.png'
                if content and content.grab().save(str(dest/full)):entry['full']='screens/'+full
        entries.append(entry)

    def page(number,title,route,arg=None):
        window.render_page(route,arg);capture(number,title)

    def dialog(number,title,callback,extra=None):
        def inspect(d):
            d.show();QTest.qWait(90);capture(number,title,d)
            if extra:extra(d)
            d.reject();return QDialog.Rejected
        with patch.object(QDialog,'exec',inspect):callback()

    def click(caption):
        candidates=[b for b in window.findChildren(QPushButton) if b.isVisible() and b.text()==caption]
        check(bool(candidates),'visible action: '+caption)
        candidates[0].click();QTest.qWait(100)

    def tabs(index):
        active=next(t for t in window.findChildren(QTabWidget) if t.isVisible())
        active.setCurrentIndex(index);QTest.qWait(50)

    # Persisted plans and private feedback have the same scope as child results.
    child_word=next(e for e in db.visible_exercises(child) if e['word']=='үй')
    adult_word=next(e for e in db.visible_exercises(user) if e.get('source_key')=='story:cafe:0')
    db.save_child_plan(user,child['id'],4,['Қ','Ө','Қ'])
    check(db.child_plan(user,child['id'])['sounds']==['Қ','Ө'],'plan sounds deduplicated and persisted')
    check(db.child_plan(child,child['id'])['daily_goal']==4,'child can read own daily plan')
    denied(lambda:db.save_child_plan(child,child['id'],3,[]),'child cannot edit adult plan')
    denied(lambda:db.child_plan(other,child['id']),'unrelated parent cannot read plan')
    denied(lambda:db.save_child_plan(user,child['id'],31,[]),'plan rejects unbounded daily goal')
    denied(lambda:db.assign_exercise(user,child['id'],adult_word['id']),'adult phrase cannot be assigned to child')
    db.assign_exercise(user,child['id'],child_word['id'])
    db.assign_exercise(user,child['id'],child_word['id'])
    check(len(db.child_plan(user,child['id'])['assignments'])==1,'duplicate assignment remains one item')
    denied(lambda:db.save_feedback(user,child['id'],None,'Пікір'),'parent cannot impersonate therapist')
    db.share_with_therapist(user,child['id'],therapist['username'])
    db.save_feedback(therapist,child['id'],child_word['id'],'Келесі жолы «үй» сөзін асықпай қайталап көріңіз.',True)
    db.save_feedback(therapist,child['id'],None,'Тек маманның жеке жазбасы.',False)
    check(len(db.feedback_for(user,child['id']))==1,'parent sees only shared therapist feedback')
    check(len(db.feedback_for(therapist,child['id']))==2,'therapist sees own private feedback')
    db.revoke_therapist(user,child['id'],therapist['id'])
    denied(lambda:db.child_plan(therapist,child['id']),'revocation immediately blocks plan access')
    denied(lambda:db.save_feedback(therapist,child['id'],None,'Жазба'),'revocation immediately blocks feedback writes')
    db.share_with_therapist(user,child['id'],therapist['username'])

    window.resize(1280,850);window.show_welcome();capture(1,'Қош келдіңіз')
    for number,route,title in [(2,'login','Аккаунтқа кіру'),(3,'register','Тіркелу'),(4,'register_confirm','Поштаны растау'),(5,'reset_request','Құпиясөзді қалпына келтіру'),(52,'reset_confirm','Қалпына келтіру коды')]:
        window.show_auth();view=window.stack.currentWidget()
        if route=='register_confirm':view.registration_requested('sabina@example.com',{'challenge_id':'qa-preview','message':'Код жіберу күйінің тест көрінісі.','mode':'smtp'})
        elif route=='reset_confirm':view.reset_requested('sabina@example.com',{'message':'Қалпына келтіру формасының тест көрінісі.','mode':'smtp'})
        else:view.show_page(route)
        check(view.current_page==route,'auth page '+route+' is active')
        capture(number,title,note='Тест формасы; нақты хат жіберілмейді.')
    window.enter(user)
    page(6,'Жеке профиль','profile');page(7,'Баптаулар','settings')
    dialog(69,'Микрофонды тексеру',lambda:click('Микрофонды тексеру'))
    page(44,'Құпиясөзді өзгерту','profile','password')
    page(50,'Пошта баптаулары','profile','mail')
    page(56,'AI және дауыс баптаулары','profile','services')
    window.start_child(child['id']);capture(8,'Баланың саяхат картасы')
    page(9,'Тараудың жолы','chapter','kids-home')
    page(10,'Ойынға кіріспе','intro','kids-home')
    click('Бастайық!');capture(11,'Сөзді айтып жаттығу')
    world=window.findChild(ChildWorld);voice=world.findChild(SpeechPanel)
    before_game=len(db.speech_for(window.actor,window.actor['id']))
    if world.word_game.match:
        world.word_game.choose(world.word_game.choices.index(world.exercise['word'].casefold()))
        check(world.word_game.done,'picture game accepts the matching word')
        check(len(db.speech_for(window.actor,window.actor['id']))==before_game,'picture game never creates a speech score')
        capture(88,'Суретке сай сөзді тап: дұрыс таңдау',note='Сөзді тану ойыны; айтылым бағасы емес.')
    voice.request_id=str(uuid.uuid4())
    voice.received({'status':'scored','transcript':world.exercise['word'],'duration':2,'engine':'qa-synthetic','stars':4})
    capture(12,'Баланың әрекетіне кері байланыс',note='Синтетикалық тест нәтижесі; нақты микрофон бағасы емес.')
    # Complete real manual attempts in the temporary database, then render the session reward.
    session=window.child_session
    for eid in session['ids']:
        e=next(e for e in db.visible_exercises(child) if e['id']==eid)
        db.save_result(window.actor,eid,e['repeats'],True,request_id=str(uuid.uuid4()))
    db.complete_child_chapter(window.actor,session['chapter']);session['done']=list(session['ids'])
    world.session_end();capture(13,'Тарау аяқталды',note='Уақытша базадағы тест жаттығулары.')
    page(14,'Сөздер альбомы','library');page(46,'Дыбысты таңдау','sounds')
    page(57,'Баланың жетістіктері','results')
    dialog(68,'Балаға көмектесу',lambda:window.findChild(ChildWorld).adult_info())
    dialog(70,'Баланың дайын көмекшісі',window.open_assistant)
    dialog(53,'Ата-анаға қайту',window.return_to_adult)
    window.render_page('practice',child_word)
    QTest.qWait(250)
    world=window.findChild(ChildWorld)
    dialog(36,'Ойыннан шығуды растау',world.go_home)
    window.enter(user)
    page(15,'Ересектің саяхаты','home');page(16,'Сюжет картасы','story_map')
    page(17,'Оқиғаға кіріспе','story_intro','cafe')
    page(18,'Сөзді жаттықтыру','practice',child_word)
    page(19,'Диалог арқылы жаттығу','story','cafe')
    from learning_games import WordGame
    toggle=window.findChild(QPushButton,'storyGameToggle')
    check(toggle is not None and not toggle.isChecked(),'story preparation is optional by default')
    toggle.click();QTest.qWait(50)
    game=next(g for g in window.findChildren(WordGame) if g.isVisible())
    for word in game.word.split():
        game.choose(next(i for i,w in enumerate(game.choices) if w==word and game.buttons[i].isEnabled()))
    check(game.done,'adult sentence can be assembled in order')
    check(not next(b for b in window.findChildren(QPushButton,'branchNext') if b.isVisible()).isEnabled(),'sentence game cannot bypass the saved voice attempt')
    capture(89,'Сөйлемді құрастыр: сөйлеуге дайындық',note='Құрастыру ойыны оқиға прогресін өзгертпейді.')
    # Drive real saved-attempt callbacks until the four-line story completes.
    while True:
        choices=[b for b in window.findChildren(QPushButton,'branchChoice_coffee') if b.isVisible()]
        if choices:
            capture(95,'Оқиға: жауап жолын таңдау');choices[0].click();QTest.qWait(100)
            capture(96,'Оқиға: кофе таңдағаннан кейін')
        voices=[p for p in window.findChildren(SpeechPanel) if p.isVisible()]
        if not voices:break
        voice=voices[0];voice.request_id=str(uuid.uuid4())
        voice.received({'status':'scored','transcript':voice.exercise['word'],'duration':2,'engine':'qa-synthetic','stars':4})
        next_button=next(b for b in window.findChildren(QPushButton,'branchNext') if b.isVisible())
        check(next_button.isEnabled(),'saved attempt unlocks next story step');next_button.click();QTest.qWait(100)
    capture(20,'Сюжет аяқталды',note='Уақытша базадағы тест нәтижесі.')
    page(21,'Ересектер жаттығулары','library');page(22,'Нәтижелер','results',user['id'])
    tabs(1);capture(58,'Жаттығу тарихы')
    page(23,'Ата-ана кабинеті','family')
    dialog(45,'Бала профилін қосу',lambda:click('Бала қосу'))
    dialog(67,'Бұрынғы бала аккаунтын қосу',lambda:click('Бұрынғы аккаунтты қосу'))
    dialog(59,'Логопедке қолжетімділік',lambda:family_ui.sharing(window,child))
    page(24,'Баланың жеке жоспары','child_detail',child['id'])
    tabs(1);capture(60,'Тағайындалған жаттығулар')
    dialog(47,'Жаттығу тағайындау',lambda:workspace_ui.assignment_dialog(window,child['id']))
    page(25,'Баланың нәтижелері','results',child['id'])
    window.enter(therapist)
    page(26,'Логопед кабинеті','home');page(27,'Клиенттің жеке беті','child_detail',child['id'])
    tabs(3);capture(61,'Логопедтің пікірлері')
    dialog(54,'Пікір жазу',lambda:workspace_ui.feedback_dialog(window,child['id']))
    window.enter(admin_actor)
    page(28,'Жаттығуларды басқару','manage');page(29,'Жаттығуды өңдеу','form',child_word)
    page(30,'Пайдаланушылар мен рөлдер','users')
    dialog(48,'Рөлді өзгерту',lambda:screens.account_dialog(window,other,'role'))
    page(62,'Суперәкімші кабинеті','home')
    page(65,'Әкімші: AI және дауыс қызметтері','profile','services')
    page(66,'Әкімші: SMTP баптауы','profile','mail')
    page(63,'Жаттығу қосу','form')
    from design_system import ask
    dialog(37,'Жоюды растау',lambda:ask(window,'Жаттығуды жою','Осы жаттығуды жоясыз ба?','Жою','book'))
    window.enter(user)
    page(38,'Жаттығуларды салыстыру','analytics')
    analysis=window.findChild(AnalyticsView);analysis.tabs.setCurrentIndex(1)
    entries.pop();capture(38,'Жаттығуларды салыстыру')
    analysis.tabs.setCurrentIndex(2);capture(39,'Жеке ұсыныс')
    analysis.tabs.setCurrentIndex(0);capture(64,'Прогресс талдауы')
    page(40,'Әрекеттер тарихы','history')
    rows=reporting.load_progress_report(db,user,user['id'])
    def preview(d):capture(42,'Есептің алдын ала көрінісі',d.findChild(QTextBrowser))
    dialog(41,'Есепті сақтау',lambda:reporting.show_export_dialog(window,rows),preview)
    d=account_ui.ReportMailDialog(window,user['id'],profile_name='Сабина');d.show();capture(43,'Есепті поштаға жіберу',d);d.reject()
    def ai_tab(d):
        d.findChild(QTabWidget).setCurrentIndex(1);capture(71,'AI сұхбат',d,note='Сервис бапталмаған; бұлтқа сұрау жіберілмейді.')
    dialog(49,'Сөйлеу көмекшісі',window.open_assistant,ai_tab)
    dialog(55,'Аккаунттан шығу',window.request_logout)
    window.enter(other);page(35,'Нәтижелер әлі жоқ','results',other['id']);window.enter(user)
    window.render_page('practice',child_word)
    voice=next(p for p in window.findChildren(SpeechPanel) if p.isVisible())
    voice.failure('Микрофон ашылмады. Құрылғыны және Windows микрофон рұқсатын тексеріңіз.')
    capture(31,'Микрофон қолжетімсіз',note='Қате күйінің тест көрінісі.')
    voice.request_id=str(uuid.uuid4());voice.received({'status':'silent','transcript':'','duration':2,'engine':'qa-synthetic','stars':None})
    capture(32,'Дауыс естілмеді',note='Үнсіз жазбаның тест нәтижесі.')
    window.render_page('practice',child_word);voice=next(p for p in window.findChildren(SpeechPanel) if p.isVisible())
    stream=MagicMock()
    with patch('sounddevice.query_devices',return_value={'default_samplerate':16000}),patch('sounddevice.InputStream',return_value=stream):
        voice.start_recording();capture(51,'Дауыс жазу',note='Микрофон орнына тест құрылғысы; нақты жазба алынбайды.')
        voice.cancel_recording()
    voice.status.setText('Сөзіңді тексеріп жатырмын…');voice.action.setEnabled(False);voice.processing.show()
    capture(33,'Жазбаны өңдеу',note='Өңдеу күйінің тест көрінісі; жұмыс істейтін тану процесі бөлек тексеріледі.')
    voice.request_id=str(uuid.uuid4());voice.cancelled=False;voice.saved=False
    from db import DatabaseError
    with patch.object(db,'save_speech',side_effect=DatabaseError('qa connection')):
        voice.received({'status':'scored','transcript':child_word['word'],'duration':2,'engine':'qa-synthetic','stars':4})
    capture(34,'Қосылым үзілгенде қайта сақтау',note='Сақтау қатесі әдейі жасалған тест күйі.')
    check(voice.retry.isVisible(),'failed save exposes retry action')
    voice.retry.click();check(voice.saved and not voice.retry.isVisible(),'retry saves pending attempt after reconnect')
    # Layout checks at the supported compact size and enlarged reading size.
    window.resize(900,700)
    for route,arg in [('settings',None),('profile',None),('story_intro','cafe'),('library',None)]:
        window.render_page(route,arg);QTest.qWait(120)
        check(window.width()==900,'compact '+route+' fits window')
    window.resize(1280,850)
    db.update_settings(window.actor,0,26,window.actor['daily_goal'])
    for route in ('home','settings','library'):
        window.render_page(route);QTest.qWait(120)
        check(window.width()==1280,'26px text fits '+route+' window')
    capture(72,'Үлкейтілген мәтін: жаттығулар')
    db.update_settings(window.actor,0,18,window.actor['daily_goal'])
    from PySide6.QtCore import QPoint
    for mode,base in [('child',73),('adult',79)]:
        window.resize(1280,720);window.show_guest(mode);QTest.qWait(160)
        tour=window.stack.currentWidget();capture(base,'Қонақ: '+('балалар әлемі' if mode=='child' else 'қала оқиғалары'))
        for width,height in [(1280,720),(1024,768),(760,600)]:
            window.resize(width,height);tour.home();QTest.qWait(220)
            board=tour.findChild(JourneyBoard);ready(board);viewport=tour.scroll.viewport()
            check(window.width()==width,'guest '+mode+' respects '+str(width)+'px width')
            check(tour.scroll.horizontalScrollBar().maximum()==0,'guest '+mode+' has no horizontal scroll at '+str(width))
            if width>=1024:
                bottom=board.view.mapTo(viewport,QPoint(0,0)).y()+js(board,'document.getElementById("launch").getBoundingClientRect().bottom')
                check(0<bottom<=viewport.height(),'guest '+mode+' play button visible without scrolling at '+str(width))
            check(js(board,'document.documentElement.scrollWidth <= innerWidth'),'all '+mode+' scene content fits at '+str(width))
            js(board,'document.querySelectorAll("[data-index]")[1].focus()')
            QTest.keyClick(board.view.focusProxy(),Qt.Key_Return);QTest.qWait(80)
            check(board.current==1,'keyboard selects '+mode+' place')
            if width==1280:
                select(board,2)
                check(board.current==2,'click selects '+mode+' place and updates mission')
                check(not board.bridge.payload['reduced'],'scene motion is enabled')
                board.set_reduced(True);QTest.qWait(80)
                check(js(board,'getComputedStyle(document.querySelector(".sparkles i")).animationName')=='none','reduced motion cancels '+mode+' scene animation')
                select(board,0)
                check(board.current==0 and board.bridge.payload['reduced'],'reduced motion preserves '+mode+' navigation')
                board.set_reduced(False)
        window.resize(1280,850);tour.home();QTest.qWait(180)
        if mode=='child':tour.chapter(*__import__('learning_content').CHILD_CHAPTERS[1][1:])
        else:tour.story(__import__('learning_content').STORIES[1])
        capture(base+1,'Қонақ: тапсырмаға кіріспе')
        tour.catalog();capture(base+2,'Қонақ: сөздер кітапханасы')
        tour.exercise(tour.rows[0]);capture(base+3,'Қонақ: жаттығу үлгісі')
        check(not tour.findChildren(SpeechPanel),'complete '+mode+' tour has no recording panel')
        tour.results();capture(base+4,'Қонақ: нәтижелермен танысу')
        tour.home();window.resize(760,600);QTest.qWait(250);capture(base+5,'Қонақ: шағын терезе')
    window.resize(1280,850)
    from assistant_panel import AssistantDialog
    window.enter(user)
    d=AssistantDialog(window,adult_word,story='Кафедегі кездесу');d.show();d.tabs.setCurrentIndex(1)
    d.consent.setChecked(True);d.pending='Осы тапсырманы түсіндір.'
    d.received('Алдымен үлгіні тыңдаңыз. «Сәлеметсіз бе!» деп айтып, әңгімені бастаңыз. Содан кейін сусынға тапсырыс беріп көріңіз.')
    capture(85,'AI жауабы және тыңдау басқаруы',d,note='Интерфейстің тест жауабы. Нақты AI немесе дауыс қызметіне сұрау жіберілген жоқ.')
    check(not d.autoread.isChecked(),'assistant defaults to manual answer playback');d.reject()
    window.start_child(child['id']);window.render_page('practice',child_word)
    d=AssistantDialog(window,child_word);d.show();d.show_help('«Үй» сөзін тыңда. Содан кейін өзің айтып көр.')
    capture(86,'Баланың тапсырмаға қатысты көмекшісі',d)
    check(not d.findChildren(SpeechPanel),'child helper has no free voice question');d.reject()
    window.show_guest('adult');d=AssistantDialog(window);d.show();capture(87,'Қонаққа арналған анықтама',d)
    check(not hasattr(d,'input'),'guest help has no cloud question field');d.reject()
    from quick_practice import start,advance,planned_exercises,daily_words
    window.enter(user);window.adult_workspace='self';window.render_page('home')
    capture(90,'Ересектер: қысқа жеке жаттығу')
    start(window);session=window._quick_session
    check(bool(session) and len(session['items'])==3,'short session starts with three scoped words')
    before_short=len(db.speech_for(user,user['id'],limit=None))
    for index,item in enumerate(list(session['items'])):
        check(window.page=='practice' and session['index']==index,'short session opens correct next word')
        voice=next(v for v in window.findChildren(SpeechPanel) if v.isVisible())
        next_word=next(b for b in window.findChildren(QPushButton,'quickNext') if b.isVisible())
        check(not next_word.isEnabled(),'short session cannot skip unsaved word')
        if index==0:capture(91,'Қысқа жаттығу: бірінші сөз')
        voice.request_id=str(uuid.uuid4());voice.cancelled=False
        voice.received({'status':'scored','transcript':item['word'],'duration':2,'engine':'qa-synthetic','stars':3})
        check(next_word.isEnabled(),'saved speech unlocks next short-session word')
        if index==2:
            dialog(92,'Қысқа жаттығу: қорытынды',lambda:advance(window,item))
        else:advance(window,item)
    check(window._quick_session is None and window.page=='home','completed short session clears transient state')
    check(len(db.speech_for(user,user['id'],limit=None))==before_short+3,'short session persists exactly three attempts')
    window.start_child(child['id'])
    plan=db.child_plan(child,child['id']);visible=db.visible_exercises(child)
    planned=planned_exercises(visible,plan)
    check(any(e['letter']=='Қ' for e in planned),'child plan includes parent-selected sound')
    check(any(e['id']==child_word['id'] for e in planned),'child plan retains explicitly assigned word')
    check(daily_words(db.speech_for(child,child['id'],limit=None),db.results_for(child,child['id']))>=3,'daily child progress reads completed practice')
    capture(93,'Бала: күндік мақсат')
    window.render_page('library',{'assigned':True});capture(94,'Бала: дыбыстар мен жеке тапсырмалар')
    check(set(range(1,56)).issubset({e['id'] for e in entries}),'all 55 reference screens and states covered')
    entries.sort(key=lambda e:e['id'])
    (output/'screen-manifest.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf-8')
    tiles=[]
    for e in entries:
        full=f'<a href="{e["full"]}">Бетті толық көру</a>' if e.get('full') else ''
        tiles.append(f'<article><a href="{e["image"]}"><img loading="lazy" src="{e["image"]}" alt="{html.escape(e["title"])}"></a><div><b>{e["id"]:02d} · {html.escape(e["title"])}</b><p>{html.escape(e["note"])}</p>{full}</div></article>')
    (output/'index.html').write_text('''<!doctype html><html lang="kk"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>SproutSpeak — барлық беттер</title><style>body{margin:0;background:#fff9f2;color:#202642;font:17px "Segoe UI",sans-serif}header{padding:40px 5%}h1{font-size:38px;margin:12px 0}header p{max-width:850px;line-height:1.6}main{padding:0 5% 50px;display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:24px}article{background:white;border:1px solid #e1dfed;border-radius:24px;overflow:hidden}img{width:100%;display:block;aspect-ratio:1.5;object-fit:contain;background:#f3f0fa}article div{padding:18px}p{color:#606780;font-size:15px}a{color:#455ce9}small{font-weight:700;color:#455ce9}</style><header><small>SPROUTSPEAK · 4.7</small><h1>Барлық экрандар — нақты қосымшадан</h1><p>Балалар, ересектер, ата-ана, логопед және басқару бөлімдері. Бұл макеттер емес: PySide6 қосымшасының уақытша тест базасынан алынған скриншоттар. Сабина мен жаттығу нәтижелері — тест деректері. Суретті бассаңыз, толық өлшемде ашылады. Ұзын беттерге жеке сілтеме берілген.</p></header><main>'''+''.join(tiles)+'</main></html>',encoding='utf-8')
    return len(entries)
