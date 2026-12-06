import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import unittest
import io
import wave
from pathlib import Path
from unittest.mock import Mock,patch
from PySide6.QtWidgets import QApplication,QWidget,QLineEdit
from PySide6.QtTest import QTest
from assistant_panel import AssistantDialog
from audio_ui import ListenPanel
from speech_ui import SpeechPanel
from theme import stylesheet


class Host(QWidget):
    def __init__(self,mode='adult',guest=False,consent=False):
        super().__init__();self.actor=None if guest else {'id':7,'mode':mode,'role':'user','cloud_ai_consent':consent}
        self.page='practice';self.arg=None;self._recording=False;self.db=Mock()
        self.db.current.side_effect=lambda actor:dict(self.actor)
        def save(actor,enabled):self.actor['cloud_ai_consent']=enabled;return dict(self.actor)
        self.db.set_cloud_consent.side_effect=save
        self.db.permissions.return_value=True;self.db.speech_for.return_value=[]
        self.setStyleSheet(stylesheet(self.actor))
    def stop_audio(self,except_panel=None):
        for panel in self.findChildren(ListenPanel):
            if panel is not except_panel:panel.stop()
    def show_page(self,*args):pass


class AssistantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def setUp(self):
        self.config=patch('cloud_services.configuration',return_value={});self.config.start();self.addCleanup(self.config.stop)
        self.audio_config=patch('audio_ui.configuration',return_value={});self.audio_config.start();self.addCleanup(self.audio_config.stop)
        self.network=patch('cloud_services.request_bytes',side_effect=AssertionError('No real network in tests'));self.net=self.network.start();self.addCleanup(self.network.stop)
        self.hosts=[];self.dialogs=[]
    def tearDown(self):
        for dialog in self.dialogs:
            dialog.reject()
            if dialog.job:dialog.job.wait(2000)
        self.qt.processEvents()
        for host in self.hosts:host.close();host.deleteLater()
        self.qt.processEvents()
    def dialog(self,mode='adult',guest=False,consent=False,exercise=None):
        host=Host(mode,guest,consent);self.hosts.append(host)
        d=AssistantDialog(host,exercise,mode=mode);self.dialogs.append(d);d.show();QTest.qWait(20);return d
    def reply(self,d,text='Қала — үлкен елді мекен.'):
        d.pending='Қала деген не?';d.services={'ai':True,'tts':True,'error':''};d.tabs.setCurrentIndex(1);d.received(text)

    def test_child_has_guided_help_without_chat_or_recording(self):
        d=self.dialog('child',exercise={'word':'үй','owner_id':None})
        self.assertEqual(d.tabs.count(),1);self.assertFalse(hasattr(d,'input'))
        self.assertFalse(d.findChildren(SpeechPanel));d.show_help('«Үй» сөзін айт.');self.assertIn('Үй',d.help_answer.text())
        self.net.assert_not_called()

    def test_guest_help_never_creates_voice_or_cloud_controls(self):
        for mode in ('adult','child'):
            d=self.dialog(mode,True)
            self.assertFalse(d.findChildren(ListenPanel));self.assertFalse(d.findChildren(SpeechPanel))
            self.assertFalse(hasattr(d,'consent'));d.app.db.current.assert_not_called()

    def test_ai_without_configuration_does_not_send(self):
        d=self.dialog(consent=True);self.assertFalse(d.send_button.isEnabled())
        d.input.setText('Сәлем');d.send();self.assertIsNone(d.job);self.assertIn('бапталмаған',d.status.text());self.net.assert_not_called()

    def test_consent_is_required_even_for_direct_send(self):
        d=self.dialog();d.input.setText('Сәлем')
        with patch('cloud_services.configuration',return_value={'has_openai_key':True,'model':'fake'}),patch('cloud_services.tutor_answer') as tutor:
            d.send();tutor.assert_not_called();self.assertIn('келісім',d.status.text())

    def test_prompt_and_voice_input_never_send_automatically(self):
        d=self.dialog(consent=True)
        with patch('cloud_services.tutor_answer') as tutor:
            d.prepare_question('Мысал келтір');self.assertEqual(d.input.text(),'Мысал келтір')
            d.voice_received({'status':'transcribed','transcript':'Қала деген не?'});self.assertEqual(d.input.text(),'Қала деген не?');tutor.assert_not_called()
        self.assertIsNone(d.job)

    def test_uncertain_voice_does_not_overwrite_question(self):
        d=self.dialog(consent=True);d.input.setText('Менің сұрағым')
        d.voice_received({'status':'uncertain','transcript':'Қате болжам'})
        self.assertEqual(d.input.text(),'Менің сұрағым');self.assertIn('анық танылмады',d.status.text())

    def test_successful_reply_defaults_to_manual_listening(self):
        d=self.dialog(consent=True)
        with patch.object(d.listen,'start') as listen:self.reply(d);listen.assert_not_called()
        self.assertEqual(len(d.history),2);self.assertEqual(d.listen.text,d.answer);self.assertFalse(d.autoread.isChecked())

    def test_auto_read_only_when_enabled_and_chat_visible(self):
        d=self.dialog(consent=True);d.autoread.setChecked(True)
        with patch.object(d.listen,'start') as listen:
            self.reply(d);listen.assert_called_once()
            d.tabs.setCurrentIndex(0);d.pending='Тағы';d.received('Жаңа жауап.');self.assertEqual(listen.call_count,1)

    def test_revoke_consent_prevents_queued_reply_and_stops_audio(self):
        d=self.dialog(consent=True);token=d.generation;d.consent.setChecked(False)
        d.deliver(token,'Кеш келген жауап');self.assertFalse(d.history)
        self.assertFalse(d.listen.cloud_allowed);self.assertTrue(d.listen.cancelled)

    def test_cancel_ignores_already_queued_reply(self):
        d=self.dialog(consent=True);d.pending='Сұрақ';token=d.generation;d.cancel();d.deliver(token,'Кеш жауап')
        self.assertFalse(d.history);self.assertNotIn('Кеш жауап',d.transcript.toPlainText())

    def test_failure_restores_question_for_retry(self):
        d=self.dialog(consent=True);d.pending='Сақталған сұрақ';d.failed('Қосылым үзілді')
        self.assertEqual(d.input.text(),'Сақталған сұрақ');self.assertFalse(d.history)

    def test_private_child_word_is_not_sent_to_tts(self):
        d=self.dialog('child',exercise={'word':'Жеке мәтін','owner_id':7});d.show_help('Жеке мәтін')
        self.assertFalse(d.help_listen.cloud_allowed);self.assertFalse(d.sample.cloud_allowed)

    def test_help_and_chat_fit_compact_dialog_with_scrolling(self):
        d=self.dialog(consent=True);d.resize(640,520);d.tabs.setCurrentIndex(1);d.voice_toggle.setChecked(True);QTest.qWait(30)
        self.assertEqual(d.width(),640);self.assertEqual(d.height(),520)
        self.assertEqual(d.chat_scroll.horizontalScrollBar().maximum(),0)
        self.assertGreater(d.chat_scroll.verticalScrollBar().maximum(),0)
        self.reply(d);QTest.qWait(20)
        self.assertEqual(d.height(),520);self.assertTrue(d.autoread.isVisible());self.assertTrue(d.listen.isVisible())

    def test_voice_without_azure_uses_online_reply_worker(self):
        d=self.dialog(consent=True);d.listen.cloud_allowed=True;d.listen.set_text('Жауап')
        with patch('audio_ui.ReplyVoiceJob') as worker:
            d.listen.start();worker.assert_called_once_with('Жауап',d.app)
            worker.return_value.start.assert_called_once();d.listen.stop()
        d.listen.job=None
        self.net.assert_not_called()

    def test_ready_help_speaks_without_ai_setup(self):
        d=self.dialog();d.show_help(HELP_TEXT := 'Алдымен үлгіні тыңдаңыз.')
        self.assertTrue(d.help_listen.public_sample);self.assertTrue(d.help_listen.cloud_allowed)
        with patch('audio_ui.PublicSampleJob') as worker,patch('audio_ui.cached_sample') as path:
            path.return_value.is_file.return_value=False
            d.help_listen.start();worker.assert_called_once_with(HELP_TEXT,d.app)
            d.help_listen.stop()
        d.help_listen.job=None

    def test_help_answer_reveals_listen_button_in_small_window(self):
        from PySide6.QtCore import QPoint
        d=self.dialog();d.resize(640,520)
        d.show_help('Үлгіні тыңдап, қайталап көріңіз. '*8);QTest.qWait(50)
        point=d.help_listen.listen.mapTo(d.help_scroll.viewport(),QPoint(10,10))
        self.assertTrue(d.help_scroll.viewport().rect().contains(point))
        self.assertEqual(d.help_scroll.horizontalScrollBar().maximum(),0)

    def test_tts_requires_current_consent_on_reply_arrival(self):
        d=self.dialog(consent=True);d.listen.cancelled=False;d.app.actor['cloud_ai_consent']=False
        with patch.object(d.listen,'play') as play:d.listen.received(b'not-used');play.assert_not_called()
        self.assertIsNone(d.listen.temporary)

    def test_changing_answer_stops_and_removes_temporary_audio(self):
        d=self.dialog(consent=True);d.listen.cancelled=False
        buffer=io.BytesIO()
        with wave.open(buffer,'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(24000);f.writeframes(b'\0'*480)
        with patch.object(d.listen,'play'):
            d.listen.received(buffer.getvalue());path=d.listen.temporary;self.assertTrue(path.is_file())
            d.listen.set_text('Жаңа жауап');self.assertFalse(path.exists());self.assertIsNone(d.listen.temporary)

    def test_recording_prevents_answer_playback(self):
        d=self.dialog(consent=True);d.app._recording=True;d.listen.set_text('Жауап');d.listen.start()
        self.assertIn('жазуын',d.listen.status.text());self.net.assert_not_called()


if __name__=='__main__':unittest.main()
