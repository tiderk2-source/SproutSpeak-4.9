"""Read-only checks: never initialize accounts or consume the first password."""
import importlib
import sys

from database_config import connection_settings
from speech_engine import model_ready


def main():
    problems = []
    packages = {}
    for name in ('PySide6', 'psycopg', 'faster_whisper', 'sounddevice', 'edge_tts'):
        try:
            packages[name] = importlib.import_module(name)
            print('OK кітапхана:', name)
        except (ImportError, OSError):
            problems.append(name + ' кітапханасы жүктелмеді. start.cmd файлын іске қосыңыз.')
    if 'psycopg' in packages:
        try:
            settings = connection_settings()
            with packages['psycopg'].connect(**settings) as conn:
                conn.execute('SET TRANSACTION READ ONLY')
                if conn.execute("SELECT to_regclass('public.app_meta')").fetchone()[0] is None:
                    problems.append('База бос. Алғашқы әкімші паролін алу үшін start.cmd арқылы қосымшаны ашыңыз.')
                else:
                    version = conn.execute("SELECT value FROM app_meta WHERE key='schema_version'").fetchone()
                    if not version or version[0] != '2':
                        problems.append('База схемасы жаңартылуы керек. start.cmd арқылы қосымшаны ашыңыз.')
                    else:
                        print('OK PostgreSQL: %s:%s / %s; схема %s' %
                              (settings['host'], settings['port'], settings['dbname'], version[0]))
        except (ValueError, packages['psycopg'].Error):
            problems.append('PostgreSQL қолжетімсіз. Docker Desktop пен .env баптауын тексеріңіз.')
    if model_ready():
        print('OK жергілікті дауыс моделі')
    else:
        problems.append('Дауыс моделі жоқ. speech-setup.cmd файлын іске қосыңыз.')
    if 'sounddevice' in packages:
        try:
            device = packages['sounddevice'].query_devices(kind='input')
            print('OK микрофон анықталды; жиілік:', int(device['default_samplerate']))
            print('Дыбыс жазылған жоқ; нақты жазбаны қосымшада тексеріңіз.')
        except Exception:
            problems.append('Әдепкі микрофон анықталмады. Windows дыбыс кірісін тексеріңіз.')
    try:
        from mail_service import mail_status
        mail = mail_status()
        if mail['mode'] == 'smtp' and mail['configured']:
            print('OK SMTP баптауы бар; сыртқы хаттың жеткізілуі тексерілген жоқ.')
        elif mail['mode'] == 'local' and mail['configured']:
            print('БАПТАУ Пошта: жергілікті демо; сыртқы поштаға жіберілмейді.')
            if '--require-mail' in sys.argv:
                problems.append('Нақты SMTP поштасы бапталмаған.')
        else:
            print('БАПТАУ Пошта: Жеке профиль → Пошта бөлімін баптаңыз.')
            if '--require-mail' in sys.argv:
                problems.append('Нақты SMTP поштасы бапталмаған.')
    except (ValueError, OSError):
        problems.append('Пошта баптауы оқылмады. Жеке профиль → Пошта бөлімін тексеріңіз.')
    for problem in problems:
        print('ҚАЖЕТ:', problem)
    return int(bool(problems))


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    sys.exit(main())
