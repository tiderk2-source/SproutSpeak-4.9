"""Optional login reminder explicitly enabled on this Windows computer."""
import base64
import json
import os
from pathlib import Path
from mail_service import _dpapi
from db import DatabaseError


def hint_path():
    return Path(os.environ.get('LOCALAPPDATA',Path.home()))/'SproutSpeak'/'login-hint.json'


ROLE_NAMES = {'user': 'Пайдаланушы', 'therapist': 'Логопед',
              'admin': 'Әкімші', 'superadmin': 'Суперәкімші'}


def save_accounts(accounts):
    payload=json.dumps(accounts,ensure_ascii=False).encode('utf-8')
    path=hint_path();path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps({'protected':base64.b64encode(_dpapi(payload)).decode('ascii')}),encoding='utf-8')
    temporary.replace(path)


def read_saved():
    try:
        data=json.loads(hint_path().read_text(encoding='utf-8'))
        values=json.loads(_dpapi(base64.b64decode(data['protected'],validate=True),True).decode('utf-8'))
        rows=values if isinstance(values,list) else [values]
        return [v for v in rows if isinstance(v,dict) and isinstance(v.get('username'),str) and isinstance(v.get('password'),str)]
    except (OSError,ValueError,KeyError,TypeError):
        return []


def save_hint(username,password):
    accounts=[v for v in read_saved() if v['username'].casefold()!=username.casefold()]
    accounts.append({'username':username,'password':password})
    save_accounts(accounts)


def load_accounts(db):
    accounts=[]
    for values in read_saved():
        try:
            actor=db.authenticate(values['username'],values['password'])
            if actor['role'] in ROLE_NAMES:
                accounts.append({**values,'role':actor['role'],'mode':actor['mode']})
        except (ValueError,KeyError,TypeError,DatabaseError):
            continue
    return sorted(accounts,key=lambda v:(list(ROLE_NAMES).index(v['role']),v['mode']=='child'))


def account_label(account):
    if account['role']=='user':
        return 'Бала' if account.get('mode')=='child' else 'Ересек пайдаланушы'
    return ROLE_NAMES[account['role']]


def load_hint(db):
    return next(((v['username'],v['password']) for v in load_accounts(db) if v['role']=='user' and v.get('mode')!='child'),None)
