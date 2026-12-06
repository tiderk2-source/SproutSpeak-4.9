import argparse
import sqlite3
import sys
from pathlib import Path

from psycopg import sql


COLUMNS = {
    'users': ('id', 'username', 'pw_hash', 'salt', 'role', 'mode', 'active', 'theme', 'font_size', 'daily_goal'),
    'exercises': ('id', 'letter', 'word', 'title', 'level', 'repeats', 'instruction', 'emoji', 'color', 'grp', 'owner_id'),
    'links': ('guardian_id', 'user_id'),
    'results': ('id', 'user_id', 'exercise_id', 'done_reps', 'finished', 'self_rating', 'created_at'),
}


def import_sqlite(conn, source):
    with conn.transaction():
        return _copy_sqlite(conn, source)


def _copy_sqlite(conn, source):
    source = Path(source).resolve(strict=True)
    counts = {}
    reader = None
    try:
        reader = sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)
        reader.row_factory = sqlite3.Row
        reader.create_collation('NOCASE', lambda a, b: (a.casefold() > b.casefold()) - (a.casefold() < b.casefold()))
        reader.execute('BEGIN')
        if reader.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
            raise ValueError('Бастапқы SQLite дерекқоры зақымдалған. Көшіру тоқтатылды.')
        if reader.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError('SQLite деректерінің байланысы бұзылған. Көшіру тоқтатылды.')
        for table, columns in COLUMNS.items():
            available = {row['name'] for row in reader.execute('PRAGMA table_info(' + table + ')')}
            if not set(columns).issubset(available):
                raise ValueError('SQLite кестелерінің құрылымы сәйкес емес. Көшіру тоқтатылды.')
            if conn.execute(sql.SQL('SELECT 1 FROM {} LIMIT 1').format(sql.Identifier(table))).fetchone():
                raise ValueError('PostgreSQL бос емес. Деректерді үстінен көшіруге болмайды.')
        for table, columns in COLUMNS.items():
            rows = reader.execute('SELECT ' + ','.join(columns) + ' FROM ' + table).fetchall()
            if table == 'users' and not rows:
                raise ValueError('SQLite ішінде пайдаланушы жоқ. Бос дерекқор көшірілмейді.')
            target_columns = columns + ('username_key',) if table == 'users' else columns
            query = sql.SQL('INSERT INTO {} ({}) VALUES ({})').format(
                sql.Identifier(table),
                sql.SQL(',').join(map(sql.Identifier, target_columns)),
                sql.SQL(',').join(sql.Placeholder() for _ in target_columns),
            )
            values = [tuple(row[column] for column in columns) + ((row['username'].casefold(),) if table == 'users' else ()) for row in rows]
            if values:
                with conn.cursor() as cursor:
                    cursor.executemany(query, values)
            counts[table] = len(rows)
            if 'id' in columns:
                next_id = max(1, max((row['id'] for row in rows), default=0) + 1)
                conn.execute(sql.SQL('ALTER TABLE {} ALTER COLUMN id RESTART WITH {}').format(
                    sql.Identifier(table), sql.Literal(next_id)))
        return counts
    except sqlite3.Error:
        raise ValueError('SQLite файлын оқу мүмкін болмады. Деректер көшірілген жоқ.') from None
    finally:
        if reader is not None:
            reader.close()


if __name__ == '__main__':
    from db import DB, DatabaseError
    parser = argparse.ArgumentParser(description='Import existing SproutSpeak SQLite into empty PostgreSQL.')
    parser.add_argument('source', nargs='?', default=str(Path(__file__).with_name('soile.db')))
    args = parser.parse_args()
    try:
        database = DB(migrate_from=Path(args.source))
        if database.initialization == 'migrated':
            print('Migration completed: ' + ', '.join(f'{name}={count}' for name, count in database.migration_counts.items()))
        else:
            print('PostgreSQL is already initialized; no source data was copied or overwritten.')
        database.conn.close()
    except (ValueError, OSError, DatabaseError):
        print('Migration failed. The source SQLite file was not changed. Check database configuration and source integrity.', file=sys.stderr)
        sys.exit(1)
