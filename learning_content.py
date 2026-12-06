"""Versioned practice content; examples are not a clinical treatment programme."""
import csv
from pathlib import Path

CHILD_CHAPTERS = [
    ('kids-home', 'Үйден бастайық', 'Қоянға үйін таныстыруға көмектес.', ('үй', 'әже', 'әке')),
    ('kids-forest', 'Ормандағы достар', 'Орманда кімдер бар екенін айтайық.', ('ағаш', 'қоян', 'кірпі')),
    ('kids-fruit', 'Жеміс бағы', 'Достарға жемістерді атап бер.', ('алма', 'өрік', 'жүзім')),
    ('kids-sky', 'Аспанға қарай', 'Қоянмен бірге аспанды зертте.', ('күн', 'ұшақ', 'жұлдыз')),
    ('kids-school', 'Мектепке дайындық', 'Оқуға қажет заттарды табайық.', ('қалам', 'дәптер', 'кітап')),
    ('kids-picnic', 'Шағын саяхат', 'Достармен бірге демалуға шығайық.', ('су', 'гүл', 'көл')),
]

STORIES = [
    ('cafe', 'Кафедегі кездесу', 'Сусын таңдап, тапсырыс беріңіз.', '☕', [
        ('Сәлемдесіңіз.', 'Сәлеметсіз бе!', 'С'),
        ('Не ішетініңізді айтыңыз.', 'Маған бір кесе шай беріңізші.', 'Ш'),
        ('Бағасын сұраңыз.', 'Шай қанша тұрады?', 'Қ'),
        ('Алғыс айтыңыз.', 'Рақмет, күніңіз жақсы өтсін!', 'Ү')]),
    ('shop', 'Дүкенге барамыз', 'Қажет затты сұрап, бағасын біліңіз.', '🛒', [
        ('Сатушыға сұрақ қойыңыз.', 'Сізде жаңа нан бар ма?', 'Ң'),
        ('Жеміс сұраңыз.', 'Маған бір келі өрік беріңізші.', 'Ө'),
        ('Бағаны нақтылаңыз.', 'Барлығы қанша болады?', 'Ғ'),
        ('Төлем тәсілін айтыңыз.', 'Картамен төлеймін.', 'Ө')]),
    ('street', 'Жол табайық', 'Баратын жеріңізді сұрап, бағытты нақтылаңыз.', '🧭', [
        ('Назар аудартыңыз.', 'Кешіріңіз, сұрақ қоюға бола ма?', 'Қ'),
        ('Қайда баратыныңызды сұраңыз.', 'Кітапхана қай жерде?', 'Қ'),
        ('Бағытты нақтылаңыз.', 'Оңға бұрыламын ба?', 'Ң'),
        ('Көмек үшін рақмет айтыңыз.', 'Көмегіңізге көп рақмет!', 'Ө')]),
    ('meet', 'Жаңа таныстық', 'Өзіңізді таныстырып, әңгіме бастаңыз.', '👋', [
        ('Өзіңізді таныстырыңыз.', 'Менің атым Сабина.', 'Ң'),
        ('Танысқаныңызға қуанышты екеніңізді айтыңыз.', 'Танысқаныма қуаныштымын.', 'Қ'),
        ('Қызығушылығыңызды айтыңыз.', 'Мен кітап оқығанды ұнатамын.', 'Ұ'),
        ('Әңгімелесушіге сұрақ қойыңыз.', 'Сіз нені ұнатасыз?', 'Ұ')]),
    ('work', 'Жұмыстағы әңгіме', 'Жоспарыңызды айтып, кездесуді белгілеңіз.', '💼', [
        ('Әріптесіңізбен амандасыңыз.', 'Қайырлы таң, әріптестер!', 'Ә'),
        ('Кездесу уақытын сұраңыз.', 'Кездесу нешеде басталады?', 'С'),
        ('Жоспарыңызды айтыңыз.', 'Құжаттарды бүгін дайындаймын.', 'Ү'),
        ('Келіскеніңізді білдіріңіз.', 'Жақсы, кездескенше!', 'Қ')]),
    ('phone', 'Телефондағы сөйлесу', 'Қысқа қоңырауда ойыңызды жеткізіңіз.', '☎', [
        ('Тұтқаны көтеріп амандасыңыз.', 'Сәлеметсіз бе, тыңдап тұрмын.', 'Ң'),
        ('Қайта айтуын сұраңыз.', 'Қайталап айта аласыз ба?', 'Қ'),
        ('Баяу сөйлеуін сұраңыз.', 'Сәл баяуырақ айтыңызшы.', 'Ә'),
        ('Қоштасыңыз.', 'Рақмет, сау болыңыз!', 'Ң')]),
    ('trip', 'Сапарға дайындық', 'Билет пен уақыт туралы сөйлесіңіз.', '🚆', [
        ('Билет сұраңыз.', 'Маған бір билет керек.', 'Р'),
        ('Жолға шығу уақытын сұраңыз.', 'Пойыз қашан жүреді?', 'Ү'),
        ('Орынды нақтылаңыз.', 'Менің орным қайда?', 'Ң'),
        ('Сапар тілеңіз.', 'Сапарыңыз сәтті болсын!', 'Ә')]),
    ('guest', 'Қонақ күтеміз', 'Қонақты қарсы алып, дастарқанға шақырыңыз.', '🏠', [
        ('Қонақты қарсы алыңыз.', 'Қош келдіңіз!', 'Қ'),
        ('Төрге шақырыңыз.', 'Төрге шығыңыз.', 'Ө'),
        ('Шай ұсыныңыз.', 'Шай ішесіз бе?', 'І'),
        ('Дәм тілеңіз.', 'Асыңыз дәмді болсын!', 'Ә')]),
    ('park', 'Саябақта', 'Ауа райы мен серуен туралы әңгімелесіңіз.', '🌳', [
        ('Ауа райын сипаттаңыз.', 'Бүгін күн жылы екен.', 'Ү'),
        ('Серуенге шақырыңыз.', 'Бірге серуендейік.', 'І'),
        ('Көргеніңізді айтыңыз.', 'Ағашта құстар отыр.', 'Ғ'),
        ('Демалуды ұсыныңыз.', 'Осы жерде біраз демалайық.', 'Қ')]),
    ('library', 'Кітапханада', 'Кітапты тауып, оқу туралы сөйлесіңіз.', '📚', [
        ('Қызметкерден көмек сұраңыз.', 'Маған кітап таңдауға көмектесіңізші.', 'Ң'),
        ('Іздегеніңізді айтыңыз.', 'Қазақша әңгімелер бар ма?', 'Ә'),
        ('Оқу залын сұраңыз.', 'Оқу залы қай жерде?', 'Қ'),
        ('Кітапты алатыныңызды айтыңыз.', 'Осы кітапты аламын.', 'Л')]),
]


def story_by_id(key):
    return next((s for s in STORIES if s[0] == key), None)


def words():
    path = Path(__file__).with_name('assets') / 'content' / 'word-bank.csv'
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return [(r['Нысаналы әріп'], r['Сөз']) for r in csv.DictReader(stream)]


def migrate_learning(conn):
    conn.execute('''
        ALTER TABLE exercises ADD COLUMN IF NOT EXISTS kind TEXT NOT NULL DEFAULT 'word';
        ALTER TABLE exercises ADD COLUMN IF NOT EXISTS audience TEXT NOT NULL DEFAULT 'both';
        ALTER TABLE exercises ADD COLUMN IF NOT EXISTS source_key TEXT;
        ALTER TABLE exercises ADD COLUMN IF NOT EXISTS review_status TEXT NOT NULL DEFAULT 'draft';
        CREATE UNIQUE INDEX IF NOT EXISTS exercise_source_unique ON exercises(source_key) WHERE source_key IS NOT NULL;
        ALTER TABLE users ADD COLUMN IF NOT EXISTS cloud_ai_consent BOOLEAN NOT NULL DEFAULT FALSE;
        ALTER TABLE results ADD COLUMN IF NOT EXISTS request_id UUID;
        CREATE UNIQUE INDEX IF NOT EXISTS manual_request_unique ON results(request_id);
        CREATE TABLE IF NOT EXISTS story_progress (
            user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            story_key TEXT NOT NULL, step INTEGER NOT NULL DEFAULT 0 CHECK(step>=0),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(user_id, story_key));
    ''')
    from story_branches import migrate_branches
    migrate_branches(conn)
    if conn.execute("SELECT 1 FROM app_meta WHERE key='learning_content_version' AND value='1'").fetchone():
        return
    for letter, word in words():
        if conn.execute('SELECT 1 FROM exercises WHERE owner_id IS NULL AND lower(word)=%s AND letter=%s', (word, letter)).fetchone():
            continue
        level = 'Қиын' if letter == 'Һ' or len(word) > 9 else 'Орташа' if len(word) > 5 else 'Жеңіл'
        conn.execute('''INSERT INTO exercises(letter,word,title,level,repeats,instruction,emoji,color,grp,source_key)
            VALUES(%s,%s,%s,%s,3,%s,'',%s,%s,%s) ON CONFLICT(source_key) WHERE source_key IS NOT NULL DO NOTHING''',
            (letter, word, letter + ' — ' + word.capitalize(), level, 'Үлгіні тыңда. Асықпай айтып көр.',
             '#E4F0EC', 'Сөздер саяхаты', 'word-v1:' + word))
    for key, title, goal, icon, tasks in STORIES:
        for index, (cue, phrase, letter) in enumerate(tasks):
            conn.execute('''INSERT INTO exercises(letter,word,title,level,repeats,instruction,emoji,color,grp,kind,audience,source_key)
                VALUES(%s,%s,%s,'Орташа',1,%s,%s,'#E4F0EC',%s,'phrase','adult',%s)
                ON CONFLICT(source_key) WHERE source_key IS NOT NULL DO NOTHING''',
                (letter, phrase, title + ' · ' + str(index + 1), cue, icon, title, 'story:' + key + ':' + str(index)))
    conn.execute("INSERT INTO app_meta(key,value) VALUES('learning_content_version','1') ON CONFLICT(key) DO UPDATE SET value='1'")


class LearningMixin:
    def complete_child_chapter(self, actor, key):
        actor = self._require(actor, 'save_results')
        chapter = next((c for c in CHILD_CHAPTERS if c[0] == key), None)
        if actor['mode'] != 'child' or not chapter:
            raise ValueError('Ойын тарауы қолжетімсіз.')
        with self.conn.transaction():
            done = {r['word'] for r in self.conn.execute('''
                SELECT lower(expected) AS word FROM speech_attempts WHERE user_id=%s AND status='scored'
                UNION SELECT lower(word_snapshot) AS word FROM results WHERE user_id=%s AND finished=1''',
                (actor['id'], actor['id']))}
            if not set(chapter[3]).issubset(done):
                raise ValueError('Осы аялдамадағы үш сөзді жаттығып көріңіз.')
            self.conn.execute('''INSERT INTO story_progress(user_id,story_key,step) VALUES(%s,%s,3)
                ON CONFLICT(user_id,story_key) DO UPDATE SET step=3,updated_at=CURRENT_TIMESTAMP''', (actor['id'], key))

    def story_progress(self, actor):
        actor = self._require(actor, 'save_results')
        return {r['story_key']: r['step'] for r in self.conn.execute('SELECT story_key,step FROM story_progress WHERE user_id=%s', (actor['id'],))}

    def advance_story(self, actor, key, step, attempt_id):
        actor = self._require(actor, 'save_results')
        story = story_by_id(key)
        if actor['mode'] != 'adult' or not story or not isinstance(step, int) or not 0 <= step < len(story[4]):
            raise ValueError('Оқиға қадамы қолжетімсіз.')
        with self.conn.transaction():
            self.conn.execute('SELECT id FROM users WHERE id=%s FOR UPDATE', (actor['id'],))
            previous = self.story_progress(actor).get(key, 0)
            if step > previous:
                raise ValueError('Алдымен алдыңғы қадамды орындаңыз.')
            attempt = self.conn.execute('''SELECT a.expected,a.status,e.word AS target FROM speech_attempts a
                JOIN exercises e ON a.exercise_id=e.id
                WHERE a.request_id=%s AND a.user_id=%s AND e.source_key=%s''',
                (attempt_id, actor['id'], 'story:' + key + ':' + str(step))).fetchone()
            if not attempt or attempt['status'] != 'scored' or attempt['expected'] != attempt['target']:
                raise ValueError('Жалғастыру үшін осы репликаны айтып жаттығыңыз.')
            self.conn.execute('''INSERT INTO story_progress(user_id,story_key,step) VALUES(%s,%s,%s)
                ON CONFLICT(user_id,story_key) DO UPDATE SET step=GREATEST(story_progress.step,EXCLUDED.step),updated_at=CURRENT_TIMESTAMP''',
                (actor['id'], key, step + 1))

    def set_cloud_consent(self, actor, enabled):
        actor = self._require(actor, 'settings')
        if actor['mode'] != 'adult':
            raise ValueError('Бұл баптау ересек аккаунтына арналған.')
        with self.conn.transaction():
            self.conn.execute('UPDATE users SET cloud_ai_consent=%s WHERE id=%s', (bool(enabled), actor['id']))
        return self.current(actor)
