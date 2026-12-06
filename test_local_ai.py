import json
import unittest
from unittest.mock import patch
import cloud_services,local_ai
from test_assistant import Host
from assistant_panel import AssistantDialog
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QEventLoop,QTimer

class LocalAITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def test_local_answer_routes_without_cloud_or_key(self):
        with patch.object(cloud_services,'configuration',return_value={'provider':'local','local_model':'qwen3:4b'}),patch.object(local_ai,'chat',return_value='Сәлем!') as chat,patch.object(cloud_services,'request_bytes') as cloud:
            self.assertEqual(cloud_services.tutor_answer('Сәлем',{'word':'қала','password':'PRIVATE'},[{'role':'assistant','content':'Алдыңғы жауап'}]),'Сәлем!')
            payload=chat.call_args.args
            self.assertNotIn('PRIVATE',json.dumps(payload));self.assertIn('Алдыңғы жауап',json.dumps(payload,ensure_ascii=False));cloud.assert_not_called()
            self.assertNotIn('available_actions',json.dumps(payload[2]))
    def test_local_chat_still_allows_no_tools(self):
        with patch.object(local_ai,'ensure_server'),patch.object(local_ai,'request',return_value={'message':{'content':'Сәлем!'}}) as request:
            local_ai.chat('qwen3:4b','Қазақша жауап бер',[])
            payload=request.call_args.args[1];self.assertNotIn('tools',payload);self.assertFalse(payload['think']);self.assertEqual(payload['options']['num_ctx'],4096)
    def test_local_send_needs_no_cloud_consent_but_audio_does(self):
        with patch.object(cloud_services,'configuration',return_value={'provider':'local','local_model':'qwen3:4b'}),patch.object(local_ai,'run_cancellable',return_value='Сәлем!'):
            host=Host(consent=False);dialog=AssistantDialog(host);dialog.show();dialog.tabs.setCurrentIndex(1)
            dialog.input.setText('Сәлем');dialog.send()
            loop=QEventLoop();QTimer.singleShot(250,loop.quit);loop.exec()
            self.assertEqual(dialog.answer,'Сәлем!');self.assertEqual(len(dialog.history),2)
            self.assertTrue(dialog.listen.require_consent);self.assertFalse(dialog.consent.isChecked())
            dialog.listen.listen.click();self.assertTrue(dialog.info_toggle.isChecked());self.assertFalse(dialog.consent.isChecked())
            dialog.reject();host.close()
    def test_local_missing_model_does_not_fall_back_to_cloud(self):
        from urllib.error import HTTPError
        with patch.object(local_ai,'ensure_server'),patch.object(local_ai,'request',side_effect=HTTPError('local',404,'not found',{},None)):
            with self.assertRaisesRegex(ValueError,'модель табылмады'):local_ai.chat('missing','',[])

    def test_cancel_terminates_local_request_worker(self):
        from unittest.mock import Mock
        process=Mock();process.poll.return_value=None
        with patch.object(local_ai.subprocess,'Popen',return_value=process):
            self.assertEqual(local_ai.run_cancellable('Сәлем',{},[],lambda:True),'')
        process.terminate.assert_called_once();process.communicate.assert_not_called()

if __name__=='__main__':unittest.main()
