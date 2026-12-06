import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import database_start
import doctor
import mail_service


class StartupTests(unittest.TestCase):
    def test_existing_container_is_not_recreated(self):
        commands = []
        def run(args, **kwargs):
            commands.append(args)
            return SimpleNamespace(returncode=0, stdout='{"Running":true}')
        with patch.object(database_start, 'connection_settings', return_value={'host': 'localhost'}), \
             patch.object(database_start.shutil, 'which', return_value='docker'), \
             patch.object(database_start.subprocess, 'run', side_effect=run), \
             patch.object(database_start, 'check_database') as check, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(database_start.main(), 0)
        check.assert_called_once()
        self.assertFalse(any('compose' in cmd or 'start' in cmd for cmd in commands))

    def test_stopped_container_is_started_without_recreate(self):
        commands = []
        def run(args, **kwargs):
            commands.append(args)
            return SimpleNamespace(returncode=0, stdout='{"Running":false}')
        with patch.object(database_start, 'connection_settings', return_value={'host': 'localhost'}), \
             patch.object(database_start.shutil, 'which', return_value='docker'), \
             patch.object(database_start.subprocess, 'run', side_effect=run), \
             patch.object(database_start, 'check_database'), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(database_start.main(), 0)
        self.assertIn(['docker', 'start', 'sproutspeak-db'], commands)
        self.assertFalse(any('compose' in cmd for cmd in commands))

    def test_remote_database_does_not_start_local_docker(self):
        with patch.object(database_start, 'connection_settings', return_value={'host': 'db.example.test'}), \
             patch.object(database_start, 'check_database'), \
             patch.object(database_start.subprocess, 'run') as run:
            self.assertEqual(database_start.main(), 0)
            run.assert_not_called()

    def test_first_install_creates_container_then_checks_sql(self):
        commands = []
        def run(args, **kwargs):
            commands.append(args)
            return SimpleNamespace(returncode=1 if 'inspect' in args else 0, stdout='')
        with patch.object(database_start, 'connection_settings', return_value={'host': 'localhost'}), \
             patch.object(database_start.shutil, 'which', return_value='docker'), \
             patch.object(database_start.subprocess, 'run', side_effect=run), \
             patch.object(database_start, 'check_database') as check:
            self.assertEqual(database_start.main(), 0)
        self.assertTrue(any('compose' in cmd and 'up' in cmd for cmd in commands))
        check.assert_called_once()

    def test_wrong_database_configuration_does_not_recreate_container(self):
        import psycopg
        commands = []
        def run(args, **kwargs):
            commands.append(args)
            return SimpleNamespace(returncode=0, stdout='{"Running":true}')
        with patch.object(database_start, 'connection_settings', return_value={'host': 'localhost'}), \
             patch.object(database_start.shutil, 'which', return_value='docker'), \
             patch.object(database_start.subprocess, 'run', side_effect=run), \
             patch.object(database_start, 'check_database', side_effect=psycopg.OperationalError()), \
             patch.object(database_start.time, 'monotonic', side_effect=[0, 31]), \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError):
                database_start.main()
        self.assertFalse(any('compose' in cmd for cmd in commands))

    def test_doctor_does_not_initialize_empty_database(self):
        import psycopg
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = (None,)
        fake_pg = SimpleNamespace(connect=MagicMock(), Error=psycopg.Error)
        fake_pg.connect.return_value.__enter__.return_value = conn
        sound = SimpleNamespace(query_devices=lambda **kwargs: {'default_samplerate': 48000})
        packages = {'psycopg': fake_pg, 'sounddevice': sound}
        output = io.StringIO()
        with patch.object(doctor.importlib, 'import_module', side_effect=lambda n: packages.get(n, object())), \
             patch.object(doctor, 'connection_settings', return_value={}), \
             patch.object(doctor, 'model_ready', return_value=True), \
             patch.object(mail_service, 'mail_status', return_value={'mode': 'local', 'configured': True}), \
             patch.object(doctor.sys, 'argv', ['doctor.py']), \
             contextlib.redirect_stdout(output):
            self.assertEqual(doctor.main(), 1)
        statements = [call.args[0] for call in conn.execute.call_args_list]
        self.assertEqual(statements, ['SET TRANSACTION READ ONLY', "SELECT to_regclass('public.app_meta')"])
        self.assertIn('База бос', output.getvalue())

    def test_missing_audio_library_is_not_reported_as_missing_microphone(self):
        def load(name):
            raise ImportError(name)
        output = io.StringIO()
        with patch.object(doctor.importlib, 'import_module', side_effect=load), \
             patch.object(doctor, 'model_ready', return_value=True), \
             patch.object(mail_service, 'mail_status', return_value={'mode': 'local', 'configured': True}), \
             patch.object(doctor.sys, 'argv', ['doctor.py']), \
             contextlib.redirect_stdout(output):
            self.assertEqual(doctor.main(), 1)
        self.assertIn('sounddevice кітапханасы жүктелмеді', output.getvalue())
        self.assertNotIn('Әдепкі микрофон анықталмады', output.getvalue())


if __name__ == '__main__':
    unittest.main()
