import json
import unittest
from datetime import date
from unittest.mock import Mock, patch

from db import DB
from learning_analytics import analyze_profile
from learning_content import STORIES, words
from speech_engine import normalized, score_transcript
import cloud_services


class UpgradeTests(unittest.TestCase):
    def test_anonymous_service_access_is_rejected_before_database(self):
        db=DB.__new__(DB)
        for actor in (None,{}, {'id':None,'role':'guest'}, {'id':True,'role':'user'}):
            with self.assertRaises(ValueError): db.current(actor)
        with self.assertRaises(ValueError): db.guest('adult')

    def test_old_registration_entry_cannot_bypass_verification(self):
        db=DB.__new__(DB)
        with self.assertRaises(ValueError): db.register_account('test','12345678','test','a@example.com')

    def test_period_does_not_make_an_old_word_new(self):
        history={'profile':{'id':1,'name':'test'},'exercises':[{'id':1,'word':'қала','letter':'Қ','level':'Жеңіл'}],
            'voice':[{'exercise_id':1,'expected':'қала','status':'scored','stars':5,'created_at':'2026-09-01'}],'manual':[]}
        result=analyze_profile(history,days=30,today=date(2026,11,30))
        self.assertEqual(result['summary']['voice_attempts'],0)
        self.assertEqual(result['ranked'][0]['criteria']['novelty'],0)
        self.assertEqual(result['ranked'][0]['last_date'],'2026-09-01')

    def test_future_results_do_not_affect_recommendations(self):
        history={'profile':{'id':1,'name':'test'},'exercises':[{'id':1,'word':'қала','letter':'Қ','level':'Жеңіл'}],
            'voice':[{'exercise_id':1,'expected':'қала','status':'scored','stars':5,'created_at':'2027-01-01'}],'manual':[]}
        result=analyze_profile(history,today=date(2026,11,30))
        self.assertEqual(result['ranked'][0]['voice_attempts'],0)

    def test_content_unique_and_target_letters_present(self):
        rows=words(); self.assertEqual(len(rows),150)
        self.assertEqual(len({word for _,word in rows}),150)
        for letter,word in rows: self.assertIn(letter.lower(),word.lower())
        self.assertEqual(len(STORIES),10)
        for story in STORIES:
            self.assertEqual(len(story[4]),4)
            for _,phrase,letter in story[4]: self.assertIn(letter.lower(),phrase.lower())

    def test_kazakh_letters_remain_distinct(self):
        for first,second in [('қала','кала'),('аң','ан'),('ұн','үн'),('өрік','орік')]:
            self.assertNotEqual(normalized(first),normalized(second))
            self.assertLess(score_transcript(first,second)['stars'],5)

    def test_tutor_excludes_secrets_and_disables_storage(self):
        response={'output':[{'type':'message','content':[{'type':'output_text','text':'Қысқа жауап.'}]}]}
        with patch.object(cloud_services,'configuration',return_value={'openai_key':'test-key','model':'test-model'}), \
             patch.object(cloud_services,'request_bytes',return_value=json.dumps(response).encode()) as request:
            answer=cloud_services.tutor_answer('Сөзді түсіндір',{'word':'қала','password':'never-send-me','email':'private@example.com'})
            self.assertEqual(answer,'Қысқа жауап.')
            payload=json.loads(request.call_args.args[1]); self.assertFalse(payload['store'])
            self.assertNotIn('never-send-me',json.dumps(payload)); self.assertNotIn('private@example.com',json.dumps(payload))
            self.assertNotIn('tools',payload)

    def test_luna_reserves_short_budget_for_visible_answer(self):
        response={'output':[{'type':'message','content':[{'type':'output_text','text':'Сәлем!'}]}]}
        with patch.object(cloud_services,'configuration',return_value={'openai_key':'test','model':'gpt-6-luna'}), \
             patch.object(cloud_services,'request_bytes',return_value=json.dumps(response).encode()) as request:
            self.assertEqual(cloud_services.tutor_answer('Сәлем',{}),'Сәлем!')
            payload=json.loads(request.call_args.args[1])
            self.assertEqual(payload['reasoning'],{'effort':'none'})
            self.assertFalse(payload['store'])

    def test_tts_escapes_markup(self):
        with patch.object(cloud_services,'configuration',return_value={'azure_key':'test','region':'westeurope','voice':'kk-KZ-AigulNeural'}), \
             patch.object(cloud_services,'request_bytes',return_value=b'RIFF0000WAVE') as request:
            cloud_services.synthesize('<voice> & мәтін')
            body=request.call_args.args[1].decode()
            self.assertIn('&lt;voice&gt; &amp;',body)
            self.assertEqual(body.count('<voice '),1)

    def test_invalid_tts_region_cannot_be_used_as_url(self):
        with patch.object(cloud_services,'configuration',return_value={'azure_key':'test','region':'evil.com/path'}), \
             patch.object(cloud_services,'request_bytes') as request:
            with self.assertRaises(ValueError): cloud_services.synthesize('Сәлем')
            request.assert_not_called()

    def test_unconfigured_ai_does_not_make_network_request(self):
        with patch.object(cloud_services,'configuration',return_value={}), \
             patch.object(cloud_services,'request_bytes') as request:
            with self.assertRaises(ValueError): cloud_services.tutor_answer('Сәлем',{})
            request.assert_not_called()

    def test_user_cannot_change_service_credentials(self):
        db=Mock(); db.current.return_value={'role':'user','mode':'adult'}
        with patch.object(cloud_services,'configuration') as read:
            with self.assertRaises(ValueError): cloud_services.save_configuration(db,{}, {})
            read.assert_not_called()


if __name__=='__main__': unittest.main()
