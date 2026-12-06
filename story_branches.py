"""Authored choices; every route still requires four saved speech attempts."""
from uuid import uuid4

BRANCHES={
    'cafe':{'question':'Қай сусынды таңдайсыз?','default':'tea','options':{
        'tea':{'title':'Шай ішемін','icon':'☕','detail':'Шайға тапсырыс беріп, бағасын сұраңыз.',
               'partner':['Сәлеметсіз бе! Қош келдіңіз.','Қандай шай ішесіз?','Шайыңыз дайын.','Шай бес жүз теңге тұрады.'],
               'ending':'Шайға тапсырыс бердіңіз. Кафедегі алғашқы әңгіме аяқталды.'},
        'coffee':{'title':'Кофе ішемін','icon':'☕','detail':'Кофе сұрап, соңында әсеріңізді айтыңыз.',
                  'partner':['Сәлеметсіз бе! Қош келдіңіз.','Сізге қандай кофе дайындайын?','Кофеңіз дайын.','Кофе мың теңге тұрады. Дәмі қалай екен?'],
                  'tasks':[('Кофеге тапсырыс беріңіз.','Маған сүт қосылған кофе беріңізші.','Қ'),
                           ('Кофенің бағасын сұраңыз.','Кофе қанша тұрады?','Қ'),
                           ('Әсеріңізді айтыңыз.','Рақмет! Кофе өте дәмді екен.','Ө')],
                  'ending':'Кофе сұрап, дәмі туралы пікіріңізді жеткіздіңіз.'}}},
    'shop':{'question':'Себетке қай жемісті қосамыз?','default':'apricot','options':{
        'apricot':{'title':'Өрік аламын','icon':'🍑','detail':'Бір келі өрік алыңыз, картамен төлеңіз.',
                   'partner':['Қош келдіңіз! Не іздеп жүрсіз?','Нан бар. Қандай жеміс қосайын?','Өрікті өлшеп қойдым.','Барлығы екі мың теңге. Қалай төлейсіз?'],
                   'ending':'Өрік сатып алып, картамен төледіңіз.'},
        'apple':{'title':'Алма аламын','icon':'🍎','detail':'Екі келі алма алыңыз, қолма-қол төлеңіз.',
                 'partner':['Қош келдіңіз! Не іздеп жүрсіз?','Нан бар. Қандай жеміс қосайын?','Екі келі алма дайын.','Барлығы мың бес жүз теңге. Қалай төлейсіз?'],
                 'tasks':[('Алма сұраңыз.','Маған екі келі алма беріңізші.','І'),
                          ('Жалпы бағасын сұраңыз.','Нан мен алма қанша тұрады?','Қ'),
                          ('Төлем тәсілін айтыңыз.','Қолма-қол төлеймін.','Қ')],
                 'ending':'Алма сатып алып, қолма-қол төледіңіз.'}}},
    'street':{'question':'Қай жерге барасыз?','default':'library','options':{
        'library':{'title':'Кітапханаға','icon':'📖','detail':'Кітапханаға апаратын оң жақ жолды табыңыз.',
                   'partner':['Сәлеметсіз бе! Тыңдап тұрмын.','Қайда барғыңыз келеді?','Кітапхана оң жақта, көше соңында.','Иә, оңға бұрылыңыз. Кітапхана сол көшеде.'],
                   'ending':'Кітапханаға баратын жолды анықтадыңыз.'},
        'park':{'title':'Саябаққа','icon':'🌳','detail':'Саябаққа апаратын сол жақ жолды нақтылаңыз.',
                'partner':['Сәлеметсіз бе! Тыңдап тұрмын.','Қайда барғыңыз келеді?','Саябақ сол жақта, екі жүз метр жерде.','Дұрыс, солға бұрылып, тура жүріңіз.'],
                'tasks':[('Саябақтың орнын сұраңыз.','Саябақ қай жерде?','Қ'),
                         ('Бағытты нақтылаңыз.','Солға бұрыламын ба?','Ғ'),
                         ('Түсінгеніңізді білдіріңіз.','Рақмет, жолды түсіндім.','Ү')],
                'ending':'Саябаққа баратын жолды тауып, бағытты нақтыладыңыз.'}}},
}

def option(key,choice):
    return BRANCHES.get(key,{}).get('options',{}).get(choice)

def source_key(key,choice,step):
    if step==0 or choice==BRANCHES[key]['default']:return f'story:{key}:{step}'
    return f'branch-v1:{key}:{choice}:{step}'

def migrate_branches(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS branch_story_runs (
        user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        story_key TEXT NOT NULL, run_id UUID NOT NULL, choice_key TEXT,
        step INTEGER NOT NULL DEFAULT 0 CHECK(step BETWEEN 0 AND 4),
        after_attempt BIGINT NOT NULL DEFAULT 0, last_attempt UUID,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(user_id,story_key))''')
    if conn.execute("SELECT 1 FROM app_meta WHERE key='branch_content_version' AND value='1'").fetchone():return
    from learning_content import story_by_id
    for key,branch in BRANCHES.items():
        story=story_by_id(key)
        for choice,details in branch['options'].items():
            for index,(cue,phrase,letter) in enumerate(details.get('tasks',[]),1):
                conn.execute('''INSERT INTO exercises(letter,word,title,level,repeats,instruction,emoji,color,grp,kind,audience,source_key)
                    VALUES(%s,%s,%s,'Орташа',1,%s,%s,'#E4F0EC',%s,'phrase','adult',%s)
                    ON CONFLICT(source_key) WHERE source_key IS NOT NULL DO NOTHING''',
                    (letter,phrase,story[1]+' · '+details['title']+' · '+str(index),cue,details['icon'],story[1],source_key(key,choice,index)))
    conn.execute("INSERT INTO app_meta(key,value) VALUES('branch_content_version','1') ON CONFLICT(key) DO UPDATE SET value='1'")


class BranchStoryMixin:
    def branch_progress(self,actor):
        actor=self._require(actor,'save_results')
        if actor['mode']!='adult':return {}
        return {r['story_key']:r['step'] for r in self.conn.execute('SELECT story_key,step FROM branch_story_runs WHERE user_id=%s',(actor['id'],))}

    def _branch_actor(self,actor,key):
        actor=self._require(actor,'save_results')
        if actor['mode']!='adult' or key not in BRANCHES:raise ValueError('Бұл оқиға қолжетімсіз.')
        return actor

    def branch_story(self,actor,key,restart=False):
        actor=self._branch_actor(actor,key)
        with self.conn.transaction():
            self.conn.execute('SELECT id FROM users WHERE id=%s FOR UPDATE',(actor['id'],))
            current=self.conn.execute('SELECT * FROM branch_story_runs WHERE user_id=%s AND story_key=%s',(actor['id'],key)).fetchone()
            if current and not restart:return dict(current)
            boundary=self.conn.execute('SELECT COALESCE(MAX(id),0) AS id FROM speech_attempts WHERE user_id=%s',(actor['id'],)).fetchone()['id']
            return dict(self.conn.execute('''INSERT INTO branch_story_runs(user_id,story_key,run_id,after_attempt)
                VALUES(%s,%s,%s,%s) ON CONFLICT(user_id,story_key) DO UPDATE SET
                run_id=EXCLUDED.run_id,choice_key=NULL,step=0,after_attempt=EXCLUDED.after_attempt,last_attempt=NULL,updated_at=CURRENT_TIMESTAMP
                RETURNING *''',(actor['id'],key,str(uuid4()),boundary)).fetchone())

    def choose_story_route(self,actor,key,run_id,choice):
        actor=self._branch_actor(actor,key)
        if not option(key,choice):raise ValueError('Мұндай таңдау жоқ.')
        with self.conn.transaction():
            row=self.conn.execute('SELECT * FROM branch_story_runs WHERE user_id=%s AND story_key=%s FOR UPDATE',(actor['id'],key)).fetchone()
            if not row or str(row['run_id'])!=str(run_id) or row['step']!=1 or row['choice_key'] not in (None,choice):
                raise ValueError('Таңдау қадамы өзгерген. Оқиғаны қайта ашыңыз.')
            return dict(self.conn.execute('UPDATE branch_story_runs SET choice_key=%s,updated_at=CURRENT_TIMESTAMP WHERE user_id=%s AND story_key=%s RETURNING *',
                                          (choice,actor['id'],key)).fetchone())

    def advance_branch_story(self,actor,key,run_id,step,attempt_id):
        actor=self._branch_actor(actor,key)
        if isinstance(step,bool) or not isinstance(step,int) or not 0<=step<4 or not attempt_id:
            raise ValueError('Оқиға қадамы дұрыс емес.')
        with self.conn.transaction():
            self.conn.execute('SELECT id FROM users WHERE id=%s FOR UPDATE',(actor['id'],))
            row=self.conn.execute('SELECT * FROM branch_story_runs WHERE user_id=%s AND story_key=%s FOR UPDATE',(actor['id'],key)).fetchone()
            if not row or str(row['run_id'])!=str(run_id):raise ValueError('Оқиға жаңадан басталған. Қазіргі қадамды ашыңыз.')
            if row['step']==step+1 and str(row['last_attempt'])==str(attempt_id):return dict(row)
            if row['step']!=step or (step>0 and not option(key,row['choice_key'])):
                raise ValueError('Алдымен қазіргі қадамды аяқтаңыз және жауап жолын таңдаңыз.')
            expected_key=source_key(key,row['choice_key'],step)
            attempt=self.conn.execute('''SELECT a.id,a.status,a.expected,e.word FROM speech_attempts a JOIN exercises e ON e.id=a.exercise_id
                WHERE a.request_id=%s AND a.user_id=%s AND a.id>%s AND e.source_key=%s''',
                (attempt_id,actor['id'],row['after_attempt'],expected_key)).fetchone()
            if not attempt or attempt['status']!='scored' or attempt['expected']!=attempt['word']:
                raise ValueError('Жалғастыру үшін таңдалған репликаны айтып, нәтижесін сақтаңыз.')
            updated=self.conn.execute('''UPDATE branch_story_runs SET step=%s,after_attempt=%s,last_attempt=%s,updated_at=CURRENT_TIMESTAMP
                WHERE user_id=%s AND story_key=%s RETURNING *''',(step+1,attempt['id'],attempt_id,actor['id'],key)).fetchone()
            self.conn.execute('''INSERT INTO story_progress(user_id,story_key,step) VALUES(%s,%s,%s)
                ON CONFLICT(user_id,story_key) DO UPDATE SET step=GREATEST(story_progress.step,EXCLUDED.step),updated_at=CURRENT_TIMESTAMP''',
                (actor['id'],key,step+1))
            return dict(updated)
