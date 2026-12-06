import os
from pathlib import Path


def connection_settings():
    values = {}
    path = Path(__file__).resolve().with_name('.env')
    if path.is_file():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            key, separator, value = line.partition('=')
            if not separator:
                raise ValueError('.env файлындағы жол дұрыс емес.')
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            values[key.strip()] = value
    def get(key, default=''):
        return os.environ.get(key, values.get(key, default))
    try:
        port = int(get('POSTGRES_PORT', '55432'))
    except ValueError:
        raise ValueError('POSTGRES_PORT бүтін сан болуы керек.') from None
    if not 1 <= port <= 65535:
        raise ValueError('POSTGRES_PORT 1–65535 аралығында болуы керек.')
    password = get('POSTGRES_PASSWORD')
    if not password:
        raise ValueError('.env файлына POSTGRES_PASSWORD мәнін енгізіңіз.')
    return {
        'host': get('POSTGRES_HOST', '127.0.0.1'),
        'port': port,
        'dbname': get('POSTGRES_DB', 'soile'),
        'user': get('POSTGRES_USER', 'soile'),
        'password': password,
        'connect_timeout': 5,
        'application_name': 'SproutSpeak',
    }
