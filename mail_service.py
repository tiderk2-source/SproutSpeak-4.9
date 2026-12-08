"""Explicit local-demo delivery or TLS SMTP; credentials use Windows user DPAPI."""
import base64
import ctypes
import json
import os
import re
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import formatdate, make_msgid
from pathlib import Path
from uuid import uuid4


def normalize_email(value):
    value = str(value or '').strip()
    if len(value) > 254 or value.count('@') != 1 or any(c.isspace() for c in value):
        raise ValueError('Электрондық пошта адресін дұрыс енгізіңіз.')
    local, domain = value.rsplit('@', 1)
    if (not 1 <= len(local) <= 64 or local.startswith('.') or local.endswith('.')
            or '..' in local or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+", local)):
        raise ValueError('Электрондық пошта адресін дұрыс енгізіңіз.')
    try:
        domain = domain.encode('idna').decode('ascii').lower()
    except UnicodeError:
        raise ValueError('Электрондық пошта домені дұрыс емес.') from None
    labels = domain.split('.')
    if len(labels) < 2 or any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', x) for x in labels):
        raise ValueError('Электрондық пошта домені дұрыс емес.')
    return local.casefold() + '@' + domain


def _app_dir():
    override = os.environ.get('SPROUTSPEAK_MAIL_DATA_DIR')
    return Path(override) if override else Path(os.environ.get('LOCALAPPDATA', Path.home() / '.local/share')) / 'SproutSpeak'


def mailbox_dir():
    return Path(os.environ.get('SPROUTSPEAK_MAILBOX_DIR', _app_dir() / 'demo-mailbox'))


def _config_path():
    return _app_dir() / 'mail-config.json'


def _dpapi(data, decrypt=False):
    if os.name != 'nt':
        raise ValueError('Құпиясөзді қауіпсіз сақтау Windows жүйесінде қолжетімді. SMTP_PASSWORD орта айнымалысын қолданыңыз.')
    from ctypes import wintypes
    class Blob(ctypes.Structure):
        _fields_ = [('cbData', wintypes.DWORD), ('pbData', ctypes.POINTER(ctypes.c_ubyte))]
    source = ctypes.create_string_buffer(data)
    incoming = Blob(len(data), ctypes.cast(source, ctypes.POINTER(ctypes.c_ubyte)))
    outgoing = Blob()
    crypt = ctypes.WinDLL('crypt32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    function = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    function.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p,
                         ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    function.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    if not function(ctypes.byref(incoming), None, None, None, None, 1, ctypes.byref(outgoing)):
        raise ValueError('SMTP құпиясөзін осы Windows пайдаланушысы үшін ашу/сақтау мүмкін болмады.')
    try:
        return ctypes.string_at(outgoing.pbData, outgoing.cbData)
    finally:
        ctypes.memset(outgoing.pbData, 0, outgoing.cbData)
        kernel.LocalFree(outgoing.pbData)
        ctypes.memset(source, 0, len(data))


def _saved_config():
    path = _config_path()
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise ValueError()
        return data
    except (OSError, ValueError):
        raise ValueError('Пошта баптау файлы оқылмады. Пошта баптауларын қайта сақтаңыз.') from None


def _settings(include_password=False):
    saved = _saved_config()
    defaults = {'mode': 'smtp', 'host': 'smtp.gmail.com', 'port': 587,
                'security': 'starttls', 'sender': '', 'username': ''}
    names = {'mode': 'SPROUTSPEAK_MAIL_MODE', 'host': 'SMTP_HOST', 'port': 'SMTP_PORT',
             'security': 'SMTP_SECURITY', 'sender': 'SMTP_FROM', 'username': 'SMTP_USER'}
    values = {k: os.environ.get(names[k], saved.get(k, value)) for k, value in defaults.items()}
    try:
        values['port'] = int(values['port'])
    except (TypeError, ValueError):
        raise ValueError('SMTP порты бүтін сан болуы керек.') from None
    values['has_password'] = bool(os.environ.get('SMTP_PASSWORD') or saved.get('password_dpapi'))
    if include_password:
        password = os.environ.get('SMTP_PASSWORD', '')
        if not password and saved.get('password_dpapi') and values['mode'] == 'smtp':
            try:
                password = _dpapi(base64.b64decode(saved['password_dpapi'], validate=True), True).decode('utf-8')
            except (ValueError, UnicodeError):
                raise ValueError('Сақталған SMTP құпиясөзі ашылмады. Оны қайта енгізіңіз.') from None
        values['password'] = password
    return values


def _validate_settings(values):
    if values['mode'] not in ('local', 'smtp'):
        raise ValueError('Пошта режимі local немесе smtp болуы керек.')
    if values['mode'] == 'local':
        return
    host = str(values['host']).strip()
    if not host or len(host) > 253 or any(c.isspace() for c in host):
        raise ValueError('SMTP серверінің адресін енгізіңіз.')
    if not 1 <= values['port'] <= 65535:
        raise ValueError('SMTP порты 1–65535 аралығында болуы керек.')
    if values['security'] not in ('starttls', 'ssl', 'none'):
        raise ValueError('SMTP қорғаныс режимі дұрыс емес.')
    if values['security'] == 'none' and host.lower() not in ('localhost', '127.0.0.1', '::1'):
        raise ValueError('Сыртқы SMTP сервері үшін STARTTLS немесе SSL қажет.')
    try:
        normalize_email(values['sender'])
    except ValueError:
        raise ValueError('Хат жіберу қызметі бапталмаған: жіберушінің пошта адресін «Жеке профиль → Пошта» бөлімінде енгізіңіз.') from None
    if host.lower() == 'smtp.gmail.com' and (not values['username'] or not values['has_password']):
        raise ValueError('Gmail адресі мен қолданба құпиясөзін енгізіңіз.')
    if bool(values['username']) != bool(values['has_password']):
        raise ValueError('SMTP логині мен қолданба құпиясөзі бірге берілуі керек.')
    if host.lower() == 'smtp-relay.brevo.com':
        if not values['username'] or not values['has_password']:
            raise ValueError('Brevo берген SMTP логині мен SMTP кілтін енгізіңіз. API кілтін қолданбаңыз.')
        if values['sender'].lower().endswith('@smtp-brevo.com'):
            raise ValueError('Жіберуші поштаға Brevo-да расталған email енгізіңіз. SMTP логині жіберуші адресі емес.')


def mail_status():
    values = _settings()
    try:
        _validate_settings(values)
        configured, error = True, ''
    except ValueError as exc:
        configured, error = False, str(exc)
    local = values['mode'] == 'local'
    return {**values, 'configured': configured, 'error': error,
            'label': 'Жергілікті демо: сыртқы поштаға жіберілмейді' if local else 'SMTP арқылы нақты жіберу',
            'mailbox_dir': str(mailbox_dir()), 'config_path': str(_config_path())}


def configure_mail(settings):
    allowed = {'mode', 'host', 'port', 'security', 'sender', 'username', 'password', 'clear_password'}
    if set(settings) - allowed:
        raise ValueError('Пошта баптауының белгісіз өрісі берілді.')
    previous = _saved_config()
    values = {k: v for k, v in _settings().items() if k != 'has_password'}
    values.update({k: v for k, v in settings.items() if k in allowed - {'password', 'clear_password'}})
    try:
        values['port'] = int(values['port'])
    except (TypeError, ValueError):
        raise ValueError('SMTP порты бүтін сан болуы керек.') from None
    for key in ('mode', 'host', 'security', 'sender', 'username'):
        values[key] = str(values[key]).strip()
    if values['sender']:
        values['sender'] = normalize_email(values['sender'])
    identity_changed = any(str(values.get(key, '')).strip().casefold() !=
                           str(previous.get(key, '')).strip().casefold()
                           for key in ('host', 'username'))
    # Never reuse a Gmail secret after switching the SMTP server or identity.
    encrypted = '' if settings.get('clear_password') or identity_changed else previous.get('password_dpapi', '')
    password = settings.get('password') or ''
    if password:
        if len(password) > 1024 or '\n' in password or '\r' in password:
            raise ValueError('SMTP қолданба құпиясөзі дұрыс емес.')
        if values['host'].lower() == 'smtp.gmail.com':
            password = password.replace(' ', '')
        encrypted = base64.b64encode(_dpapi(password.encode('utf-8'))).decode('ascii')
    _validate_settings({**values, 'has_password': bool(encrypted or os.environ.get('SMTP_PASSWORD'))})
    if encrypted:
        values['password_dpapi'] = encrypted
    path = _config_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name('mail-config-' + uuid4().hex + '.tmp')
        with open(temporary, 'x', encoding='utf-8') as stream:
            json.dump(values, stream, ensure_ascii=False, indent=2)
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    except OSError:
        raise ValueError('Пошта баптаулары сақталмады.') from None
    return mail_status()


def send_message(recipient, subject, body, attachment=None):
    """attachment: (filename, bytes, MIME type). Returns actual transport outcome."""
    recipient = normalize_email(recipient)
    if not subject or len(subject) > 200 or any(c in subject for c in '\r\n'):
        raise ValueError('Хат тақырыбы дұрыс емес.')
    if not isinstance(body, str) or len(body) > 100_000:
        raise ValueError('Хат мәтіні тым ұзын.')
    settings = _settings(include_password=True)
    _validate_settings(settings)
    message = EmailMessage(policy=SMTP)
    message['From'] = settings['sender'] or 'sproutspeak@demo.local'
    message['To'], message['Subject'] = recipient, subject
    message['Date'], message['Message-ID'] = formatdate(localtime=True), make_msgid(domain='sproutspeak.local')
    message.set_content(body)
    if attachment:
        filename, payload, content_type = attachment
        if (not isinstance(payload, bytes) or len(payload) > 5 * 1024 * 1024
                or not filename or Path(filename).name != filename or '\r' in filename or '\n' in filename):
            raise ValueError('Есеп тіркемесі дұрыс емес немесе 5 МБ-тан үлкен.')
        if content_type not in ('text/csv', 'application/pdf', 'text/html'):
            raise ValueError('Тіркеме CSV, PDF немесе HTML болуы керек.')
        major, minor = content_type.split('/')
        message.add_attachment(payload, maintype=major, subtype=minor, filename=filename)
    if settings['mode'] == 'local':
        message['X-SproutSpeak-Delivery'] = 'LOCAL DEMO ONLY - not sent to external email'
        try:
            folder = mailbox_dir()
            folder.mkdir(parents=True, exist_ok=True)
            name = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-') + uuid4().hex + '.eml'
            path = folder / name
            with open(path, 'xb') as stream:
                stream.write(message.as_bytes())
            os.chmod(path, 0o600)
        except OSError:
            raise ValueError('Жергілікті демо хат сақталмады.') from None
        return {'mode': 'local', 'path': str(path),
                'message': 'Демо хат компьютердегі пошта қалтасына сақталды. Сыртқы адреске жіберілген жоқ.'}
    context = ssl.create_default_context()
    authenticating = False
    try:
        if settings['security'] == 'ssl':
            connection = smtplib.SMTP_SSL(settings['host'], settings['port'], timeout=15, context=context)
        else:
            connection = smtplib.SMTP(settings['host'], settings['port'], timeout=15)
        with connection as smtp:
            smtp.ehlo()
            if settings['security'] == 'starttls':
                smtp.starttls(context=context)
                smtp.ehlo()
            if settings['username']:
                authenticating = True
                smtp.login(settings['username'], settings['password'])
                authenticating = False
            refused = smtp.send_message(message)
            if refused:
                raise ValueError('SMTP сервері алушы адресін қабылдамады.')
    except smtplib.SMTPAuthenticationError as error:
        # Provider response text may contain account information; expose only its code.
        code = f' (SMTP {error.smtp_code})' if type(error.smtp_code) is int and 100 <= error.smtp_code <= 599 else ''
        if str(settings['host']).strip().lower() == 'smtp.gmail.com':
            raise ValueError('Gmail кіруді қабылдамады' + code + '. Google аккаунтында екі қадамды растауды қосып, '
                             'жаңа 16 таңбалы қолданба құпиясөзін жасаңыз. Оны Пошта баптауына енгізіп, қайта сақтаңыз.') from None
        if str(settings['host']).strip().lower() == 'smtp-relay.brevo.com':
            raise ValueError('Brevo кіруді қабылдамады' + code + '. Brevo → SMTP & API → SMTP бөліміндегі Login пен SMTP кілтін енгізіңіз. API кілті жарамайды.') from None
        raise ValueError('SMTP сервері кіруді қабылдамады' + code +
                         '. SMTP логині мен осы сервис берген құпиясөзді немесе SMTP кілтін тексеріңіз.') from None
    except smtplib.SMTPServerDisconnected:
        if authenticating:
            if str(settings['host']).strip().lower() == 'smtp.gmail.com':
                raise ValueError('Gmail-ге кіру кезінде байланыс үзілді. Gmail қолданба құпиясөзін және '
                                 'екі қадамды растауды тексеріп, қайта көріңіз.') from None
            raise ValueError('SMTP серверіне кіру кезінде байланыс үзілді. Қосылымды, SMTP логині мен '
                             'осы сервис берген құпиясөзді немесе SMTP кілтін тексеріңіз.') from None
        raise ValueError('Хат SMTP арқылы жіберілмеді. Сервер, қосылым және қолданба құпиясөзін тексеріңіз.') from None
    except (smtplib.SMTPSenderRefused, smtplib.SMTPDataError):
        if str(settings['host']).strip().lower() == 'smtp-relay.brevo.com':
            raise ValueError('Brevo хатты қабылдамады. Жіберуші email расталғанын, SMTP қызметі қосылғанын және жіберу лимитін тексеріңіз.') from None
        raise ValueError('SMTP сервері хатты қабылдамады. Жіберуші адресі мен сервис баптауын тексеріңіз.') from None
    except (OSError, smtplib.SMTPException):
        raise ValueError('Хат SMTP арқылы жіберілмеді. Сервер, қосылым және қолданба құпиясөзін тексеріңіз.') from None
    return {'mode': 'smtp', 'message': 'SMTP сервері хатты қабылдады. Алушының кіріс және спам қалтасын тексеріңіз.'}
