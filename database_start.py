"""Start PostgreSQL while preserving an existing shared Docker container."""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from database_config import connection_settings

ROOT = Path(__file__).resolve().parent

for stream in (sys.stdout, sys.stderr):
    if stream is not None and hasattr(stream, 'reconfigure'):
        stream.reconfigure(encoding='utf-8')


def check_database(settings):
    import psycopg
    with psycopg.connect(**settings) as conn:
        conn.execute('SELECT 1').fetchone()
    print('PostgreSQL дайын: %s:%s / %s' %
          (settings['host'], settings['port'], settings['dbname']), flush=True)


def main():
    settings = connection_settings()
    import psycopg
    if settings['host'] not in ('127.0.0.1', 'localhost', '::1'):
        try:
            check_database(settings)
        except psycopg.Error:
            raise ValueError('Қашықтағы PostgreSQL қолжетімсіз. .env баптауын тексеріңіз.') from None
        return 0
    docker = shutil.which('docker')
    if not docker:
        raise ValueError('Docker Desktop табылмады.')

    def ready():
        try:
            return subprocess.run([docker, 'info', '--format', '{{.ServerVersion}}'],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  timeout=10).returncode == 0
        except subprocess.TimeoutExpired:
            return False

    if not ready():
        print('Docker Desktop іске қосылуда…', flush=True)
        subprocess.run([docker, 'desktop', 'start'], check=True, timeout=120)
        deadline = time.monotonic() + 90
        while not ready():
            if time.monotonic() >= deadline:
                raise ValueError('Docker Desktop дайын емес. Оны ашып, қайта көріңіз.')
            time.sleep(2)

    existing = subprocess.run(
        [docker, 'container', 'inspect', '--format',
         '{{json .State}}', 'sproutspeak-db'],
        capture_output=True, text=True, timeout=15)
    if existing.returncode == 0:
        state = json.loads(existing.stdout)
        if not state.get('Running'):
            subprocess.run([docker, 'start', 'sproutspeak-db'], check=True, timeout=90)
        print('Docker: sproutspeak-db контейнері қолданылады.', flush=True)
    else:
        subprocess.run([docker, 'compose', 'up', '-d', '--wait', '--wait-timeout', '90'],
                       cwd=ROOT, check=True, timeout=300)

    deadline = time.monotonic() + 30
    while True:
        try:
            check_database(settings)
            return 0
        except psycopg.OperationalError:
            if time.monotonic() >= deadline:
                raise ValueError('Контейнер бар, бірақ базаға кіру мүмкін емес. '
                                 '.env ішіндегі база атауын, порт пен құпиясөзді тексеріңіз. '
                                 'Бар деректер өзгертілген жоқ.') from None
            time.sleep(2)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except ImportError:
        print('PostgreSQL кітапханасы орнатылмаған. start.cmd файлын іске қосыңыз.', file=sys.stderr)
        sys.exit(1)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
    except (OSError, subprocess.SubprocessError):
        print('PostgreSQL іске қосылмады. Docker Desktop пен .env баптауын тексеріңіз.', file=sys.stderr)
        sys.exit(1)
