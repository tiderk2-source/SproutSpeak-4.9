import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import unittest
from datetime import date
from unittest.mock import Mock,patch
from PySide6.QtWidgets import QApplication,QPushButton,QDialog
from PySide6.QtCore import QEventLoop,QTimer
from test_assistant import Host
import quick_practice as quick

WORDS=[dict(id=i,word=w,title=w,letter=w[0].upper(),kind='word',level='Жеңіл',instruction='Асықпай айт.',repeats=3,owner_id=None,emoji='') for i,w in enumerate(['алма','қала','өрік'],1)]

class QuickPracticeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def host(self):
        host=Host();host.actor.update(font_size=18,theme=0);host.attempt=lambda fn:(fn(),True)[1];host.show_page=Mock()
        host._quick_session={'owner':7,'items':WORDS,'index':0,'done':[]}
        host.db.visible_exercises.return_value=WORDS
        self.addCleanup(host.close)
        return host
    def test_daily_progress_deduplicates_and_excludes_unfinished_and_other_dates(self):
        voice=[dict(created_at='2026-12-06 10:00',exercise_id=1,expected=' Алма ',status='scored'),
               dict(created_at='2026-12-06',exercise_id=1,expected='алма',status='scored'),
               dict(created_at='2026-12-06',exercise_id=2,expected='қала',status='silent'),
               dict(created_at='2026-12-05',exercise_id=3,expected='өрік',status='scored')]
        manual=[dict(created_at='2026-12-06',exercise_id=1,word='алма',finished=True),
                dict(created_at='2026-12-06',exercise_id=2,word='қала',finished=True),
                dict(created_at='2026-12-06',exercise_id=3,word='өрік',finished=False)]
        self.assertEqual(quick.daily_words(voice,manual,date(2026,12,6)),2)
    def test_selection_uses_scoped_words_only(self):
        history={'profile':{'id':7,'name':'test'},'voice':[],'manual':[],
                 'exercises':WORDS+[dict(WORDS[0],id=4,kind='phrase')]}
        selected=quick.select_words(history)
        self.assertEqual({e['id'] for e in selected},{1,2,3})
        self.assertEqual(len(quick.select_words(dict(history,exercises=WORDS[:1]))),1)
    def test_plan_unions_assignments_and_sounds_within_visible_catalog(self):
        plan={'assignments':[WORDS[0],dict(id=99)],'sounds':['қ','Қ']}
        self.assertEqual([e['id'] for e in quick.planned_exercises(WORDS,plan)],[1,2])
        self.assertEqual(quick.planned_exercises(WORDS,{}),[])
    def test_session_does_not_cross_profile_or_exercise(self):
        host=self.host();self.assertIsNotNone(quick.current(host,WORDS[0]))
        self.assertIsNone(quick.current(host,WORDS[1]));host.actor['id']=8
        self.assertIsNone(quick.current(host,WORDS[0]))
    def test_advance_requires_saved_completion(self):
        host=self.host();quick.advance(host,WORDS[0]);host.show_page.assert_not_called()
        host._quick_session['done']=[1];quick.advance(host,WORDS[0])
        host.show_page.assert_called_once_with('practice',WORDS[1])
    def test_last_word_clears_session_and_returns_home(self):
        host=self.host();host._quick_session.update(index=2,done=[1,2,3])
        with patch.object(QDialog,'exec',return_value=QDialog.Accepted):quick.advance(host,WORDS[2])
        self.assertIsNone(host._quick_session);host.show_page.assert_called_once_with('home')
    def test_unscored_speech_does_not_unlock_next(self):
        from practice_ui import practice
        from speech_ui import SpeechPanel
        host=self.host();widget=practice(host,WORDS[0]);widget.show();self.addCleanup(widget.close)
        next_word=widget.findChild(QPushButton,'quickNext');voice=widget.findChild(SpeechPanel)
        self.assertFalse(next_word.isEnabled())
        voice.evaluated.emit({'status':'silent','stars':None});self.assertFalse(next_word.isEnabled())
        voice.evaluated.emit({'status':'scored','stars':2});self.assertTrue(next_word.isEnabled())
        voice.evaluated.emit({'status':'scored','stars':3});self.assertEqual(host._quick_session['done'],[1])
        next_word.click();host.show_page.assert_called_once_with('practice',WORDS[1])
    def test_manual_completion_advances_only_after_successful_save(self):
        import adults
        host=self.host();widget=adults.practice(host,WORDS[0]);widget.show();self.addCleanup(widget.close)
        buttons=widget.findChildren(QPushButton)
        repeat=next(b for b in buttons if b.text()=='Қайталауды белгілеу')
        save=next(b for b in buttons if b.text()=='Нәтижені сақтау')
        for _ in range(3):repeat.click()
        host.attempt=lambda fn:False;save.click();host.show_page.assert_not_called()
        host.attempt=lambda fn:(fn(),True)[1];save.click()
        host.db.save_result.assert_called_once();host.show_page.assert_called_once_with('practice',WORDS[1])

class AssistantRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def test_new_chat_cancels_context_and_ignores_late_reply(self):
        from assistant_panel import AssistantDialog
        with patch('cloud_services.configuration',return_value={}):
            host=Host();dialog=AssistantDialog(host);dialog.show()
            dialog.history=[{'role':'user','content':'ескі'}];dialog.pending='күтуде';dialog.answer='жауап'
            dialog.input.setText('мәтін');token=dialog.generation
            with patch('design_system.ask',return_value=False):dialog.clear_conversation()
            self.assertTrue(dialog.history)
            with patch('design_system.ask',return_value=True):dialog.clear_conversation()
            dialog.deliver(token,'Кеш жауап')
            self.assertEqual(dialog.history,[]);self.assertEqual(dialog.input.text(),'');self.assertEqual(dialog.answer,'')
            dialog.reject();host.close()
    def test_local_model_check_distinguishes_missing_and_offline(self):
        import local_ai
        with patch.object(local_ai,'request',return_value={'models':[{'name':'qwen3.5:4b'}]}):
            self.assertIn('дайын',local_ai.readiness('qwen3.5:4b'))
            self.assertIn('орнатылмаған',local_ai.readiness('missing'))
        with patch.object(local_ai,'request',side_effect=OSError()):
            self.assertIn('қосылу мүмкін болмады',local_ai.readiness('qwen3.5:4b'))
    def test_readiness_widget_checks_without_blocking_ui(self):
        from assistant_ui import ServiceSettings
        host=Host();widget=ServiceSettings(host)
        with patch('local_ai.readiness',return_value='Жергілікті AI дайын.'):
            widget.verify_local();self.assertFalse(widget.check_local.isEnabled())
            loop=QEventLoop();QTimer.singleShot(180,loop.quit);loop.exec()
        self.assertTrue(widget.check_local.isEnabled());self.assertIn('дайын',widget.status.text())
        widget.close();host.close()

class NavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def test_navigation_wraps_on_resize_without_clipping_buttons(self):
        from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel
        from PySide6.QtTest import QTest
        from navigation_layout import AdaptiveNavigation
        shell=QWidget();outer=QVBoxLayout(shell);header=QHBoxLayout();outer.addLayout(header)
        header.addWidget(QLabel('SproutSpeak'));header.addStretch()
        header.addWidget(QPushButton('Көмекші'));header.addWidget(QPushButton('Nurasyl'))
        nav=QHBoxLayout()
        for title in ('Саяхат','Жаттығулар','Нәтижелер'):nav.addWidget(QPushButton(title))
        flow=AdaptiveNavigation(shell,outer,header,nav);outer.addStretch()
        shell.resize(1280,700);shell.show();QTest.qWait(30);self.assertTrue(flow.inline)
        shell.resize(760,700);QTest.qWait(30);self.assertFalse(flow.inline)
        for button in flow.bar.findChildren(QPushButton):self.assertGreaterEqual(button.width(),button.sizeHint().width())
        shell.resize(1280,700);QTest.qWait(30);self.assertTrue(flow.inline)
        flow.large_text=True;flow.reflow();self.assertFalse(flow.inline);shell.close()

if __name__=='__main__':unittest.main()
