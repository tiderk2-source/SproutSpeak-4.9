import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

import mail_service as mail


class BrevoMailTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {'SPROUTSPEAK_MAIL_DATA_DIR': self.temp.name}, clear=True)
        self.env.start()
        self.settings = dict(mode='smtp', host='smtp-relay.brevo.com', port=587,
                             security='starttls', sender='sender@example.com',
                             username='test@smtp-brevo.com', password='test-smtp-secret')

    def tearDown(self):
        self.env.stop(); self.temp.cleanup()

    def test_key_is_protected_and_status_does_not_expose_it(self):
        state = mail.configure_mail(self.settings)
        self.assertTrue(state['configured'])
        self.assertNotIn('password', state)
        self.assertNotIn('test-smtp-secret', mail._config_path().read_text())
        self.assertEqual(mail._settings(True)['password'], 'test-smtp-secret')

    def test_switch_from_gmail_cannot_reuse_old_key(self):
        mail.configure_mail({**self.settings, 'host': 'smtp.gmail.com', 'username': 'sender@example.com'})
        with self.assertRaises(ValueError):
            mail.configure_mail({**self.settings, 'password': ''})
        self.assertEqual(mail.mail_status()['host'], 'smtp.gmail.com')

    def test_smtp_login_is_not_a_sender(self):
        with self.assertRaises(ValueError):
            mail.configure_mail({**self.settings, 'sender': 'test@smtp-brevo.com'})

    def test_missing_brevo_credentials_rejected(self):
        with self.assertRaises(ValueError):
            mail.configure_mail({**self.settings, 'username': '', 'password': ''})

    def test_brevo_sends_over_tls_to_requested_recipient(self):
        mail.configure_mail(self.settings)
        connection = MagicMock()
        smtp = connection.__enter__.return_value
        smtp.send_message.return_value = {}
        with patch.object(mail.smtplib, 'SMTP', return_value=connection):
            result = mail.send_message('learner@example.com', 'SproutSpeak', 'Сынақ')
        self.assertEqual(result['mode'], 'smtp')
        smtp.starttls.assert_called_once()
        smtp.login.assert_called_once_with('test@smtp-brevo.com', 'test-smtp-secret')
        self.assertEqual(smtp.send_message.call_args.args[0]['To'], 'learner@example.com')

    def test_provider_response_is_sanitized(self):
        mail.configure_mail(self.settings)
        connection = MagicMock()
        connection.__enter__.return_value.login.side_effect = mail.smtplib.SMTPAuthenticationError(535, b'secret-provider-detail')
        with patch.object(mail.smtplib, 'SMTP', return_value=connection):
            with self.assertRaises(ValueError) as error:
                mail.send_message('learner@example.com', 'SproutSpeak', 'Сынақ')
        self.assertIn('Brevo', str(error.exception))
        self.assertNotIn('secret-provider-detail', str(error.exception))


if __name__ == '__main__':
    unittest.main()
