import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from PySide6.QtWidgets import QApplication, QWidget
from audio_ui import ListenPanel, PublicSampleJob
from sample_voice import cached_sample, fetch_sample, online_speech


class SampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        env = patch.dict(os.environ, LOCALAPPDATA=self.folder.name)
        env.start(); self.addCleanup(env.stop)
        self.host = QWidget(); self.host.actor = {'role': 'user', 'mode': 'adult'}
        self.host.db = Mock(); self.host.db.current.return_value = self.host.actor
        self.host.stop_audio = Mock(); self.host._recording = False

    def tearDown(self):
        self.host.close(); self.host.deleteLater(); self.qt.processEvents()

    def test_cached_public_sample_works_without_network(self):
        path = cached_sample('Қала'); path.parent.mkdir(parents=True); path.write_bytes(b'cached')
        panel = ListenPanel(self.host, 'Қала', parent=self.host, public_sample=True)
        with patch.object(panel, 'play') as play, patch('audio_ui.configuration') as cloud:
            panel.start(); play.assert_called_once_with(path); cloud.assert_not_called()
        with patch('edge_tts.Communicate', side_effect=AssertionError('offline')):
            self.assertEqual(fetch_sample('Қала'), path)

    def test_private_text_does_not_use_public_voice(self):
        panel = ListenPanel(self.host, 'Жеке сөз', parent=self.host, cloud_allowed=False)
        with patch('audio_ui.PublicSampleJob') as job:
            panel.start(); job.assert_not_called()
        self.assertIn('өшірулі', panel.status.text())

    def test_ai_answer_cannot_bypass_consent_or_use_sample_provider(self):
        panel = ListenPanel(self.host, 'Жауап', parent=self.host, require_consent=True, public_sample=True)
        with patch('audio_ui.PublicSampleJob') as job:
            panel.start(); job.assert_not_called()
        self.assertFalse(panel.public_sample); self.assertIn('келісімін', panel.status.text())

    def test_recording_blocks_even_cached_playback(self):
        self.host._recording = True
        panel = ListenPanel(self.host, 'Қала', parent=self.host, public_sample=True)
        with patch.object(panel, 'play') as play, patch('audio_ui.PublicSampleJob') as job:
            panel.start(); play.assert_not_called(); job.assert_not_called()

    def test_cancelled_download_leaves_no_cache_or_partial_file(self):
        class FakeSpeech:
            async def stream(self):
                yield {'type': 'audio', 'data': b'data'}
        with patch('edge_tts.Communicate', return_value=FakeSpeech()):
            with self.assertRaises(InterruptedError): fetch_sample('Қала', lambda: True)
        self.assertEqual(list(cached_sample('Қала').parent.iterdir()), [])

    def test_cancelled_worker_never_emits_ready(self):
        job = PublicSampleJob('Қала', self.host); seen = []
        job.ready.connect(seen.append)
        with patch('audio_ui.fetch_sample', return_value=Path('unused')), patch.object(job, 'isInterruptionRequested', return_value=True):
            job.run()
        self.assertEqual(seen, [])

    def test_failure_leaves_no_partial_cache_and_can_retry(self):
        class FailedSpeech:
            async def stream(self):
                yield {'type': 'audio', 'data': b'partial'}
                raise OSError('offline')
        class GoodSpeech:
            async def stream(self):
                yield {'type': 'audio', 'data': b'complete'}
        with patch('edge_tts.Communicate', return_value=FailedSpeech()):
            with self.assertRaises(OSError): fetch_sample('Үй')
        self.assertEqual(list(cached_sample('Үй').parent.iterdir()), [])
        with patch('edge_tts.Communicate', return_value=GoodSpeech()):
            self.assertEqual(fetch_sample('Үй').read_bytes(), b'complete')

    def test_conversation_speech_never_creates_a_persistent_cache(self):
        class FakeSpeech:
            async def stream(self):
                yield {'type':'audio','data':b'ephemeral-mp3'}
        with patch('edge_tts.Communicate',return_value=FakeSpeech()):
            self.assertEqual(online_speech('Жеке жауап'),b'ephemeral-mp3')
        self.assertFalse(cached_sample('Жеке жауап').exists())

    def test_reply_audio_is_deleted_on_stop(self):
        self.host.actor['cloud_ai_consent']=True
        panel=ListenPanel(self.host,'Жауап',parent=self.host,online_reply=True)
        with patch.object(panel,'play'):
            panel.received(b'mp3','.mp3');path=panel.temporary
            self.assertEqual(path.suffix,'.mp3');self.assertTrue(path.exists())
            panel.stop();self.assertFalse(path.exists())

    def test_reply_fallback_is_blocked_without_current_consent(self):
        panel=ListenPanel(self.host,'Жауап',parent=self.host,online_reply=True)
        with patch('audio_ui.ReplyVoiceJob') as worker:
            panel.start();worker.assert_not_called()
        self.assertIn('келісім',panel.status.text())

    def test_cancel_closes_online_stream(self):
        closed=[]
        class FakeSpeech:
            async def stream(self):
                try:
                    yield {'type':'audio','data':b'partial'}
                finally:closed.append(True)
        with patch('edge_tts.Communicate',return_value=FakeSpeech()):
            with self.assertRaises(InterruptedError):online_speech('Қала',lambda:True)
        self.assertEqual(closed,[True])


if __name__ == '__main__': unittest.main()
