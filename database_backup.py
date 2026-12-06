"""Save a PostgreSQL dump outside the Docker volume."""
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from database_config import connection_settings

if sys.stdout is not None and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr is not None and hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')


def main():
    root = Path(__file__).resolve().parent
    config = connection_settings()
    folder = root / 'backups'
    folder.mkdir(exist_ok=True)
    target = folder / ('soile_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.dump')
    temporary = target.with_suffix('.partial')
    try:
        with temporary.open('xb') as stream:
            subprocess.run(['docker', 'compose', 'exec', '-T', 'db', 'pg_dump',
                            '-U', config['user'], '-d', config['dbname'],
                            '--format=custom', '--no-owner', '--no-acl'],
                           cwd=root, stdout=stream, check=True, timeout=120)
        if temporary.stat().st_size == 0:
            raise ValueError('Резерв көшірме бос.')
        temporary.rename(target)
        print('Резерв көшірме: ' + str(target))
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print('Көшірме жасалмады: ' + str(error), file=sys.stderr)
        sys.exit(1)
