"""Local report export and native preview; callers supply already scoped rows."""
import csv
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path
import os
import tempfile


REPORT_TITLE = 'SproutSpeak — жаттығу нәтижелері'
STATUS_NAMES = {'scored': 'Бағаланды', 'silent': 'Дауыс естілмеді',
                'clipped': 'Дыбыс тым қатты', 'uncertain': 'Сенімсіз тану',
                'manual': 'Дауыссыз жаттығу'}


def load_progress_report(db, actor, user_id=None, period='all', query='', expected_actor_id=None):
    """Read fresh authorized rows for one fixed export request, never a UI cache."""
    current = db.current(actor)
    if expected_actor_id is not None and current.get('id') != expected_actor_id:
        raise ValueError('Аккаунт өзгерді. Есепті өз аккаунтыңыздан қайта ашыңыз.')
    if period not in ('all', 'week', 'today'):
        raise ValueError('Есеп кезеңі дұрыс емес.')
    if not isinstance(query, str) or len(query) > 1000:
        raise ValueError('Іздеу мәтіні тым ұзын.')
    allowed = db.result_scope(current, user_id)
    voice = db.speech_for(current, user_id, limit=None)
    manual = db.results_for(current, user_id)
    if allowed is not None and any(r.get('user_id') not in allowed for r in voice + manual):
        raise ValueError('Есеп деректері рұқсат етілген профильге сәйкес емес.')
    if period != 'all':
        start = date.today() - timedelta(days=6) if period == 'week' else date.today()
        voice = [r for r in voice if str(r.get('created_at', ''))[:10] >= start.isoformat()]
        manual = [r for r in manual if str(r.get('created_at', ''))[:10] >= start.isoformat()]
    term = query.strip().casefold()
    if term:
        voice = [r for r in voice if term in ' '.join(str(r.get(k) or '') for k in ('expected', 'transcript', 'username')).casefold()]
        manual = [r for r in manual if term in ' '.join(str(r.get(k) or '') for k in ('word', 'username')).casefold()]
    rows = progress_report_rows(voice, manual)
    if not rows:
        raise ValueError('Таңдалған профиль мен кезеңде сақтайтын нәтиже жоқ.')
    return rows


def progress_report_rows(voice_rows, manual_rows):
    rows = [dict(row) for row in voice_rows]
    for row in manual_rows:
        item = dict(row)
        item.update(expected=row.get('word', ''),
                    transcript=f"{row.get('done_reps', 0)} рет · " + ('аяқталды' if row.get('finished') else 'аяқталмады'),
                    stars=None, status='manual', engine='manual-practice')
        rows.append(item)
    return sorted(rows, key=lambda r: (str(r.get('created_at', '')), r.get('id', 0)), reverse=True)


def safe_cell(value):
    text = '' if value is None else str(value)
    return "'" + text if text.lstrip().startswith(('=', '+', '-', '@', '\t', '\r', '\n')) else text


def export_speech(path, rows):
    with open(path, 'w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.writer(stream)
        writer.writerow(['Күні', 'Профиль', 'Тапсырма', 'Танылған мәтін / әрекет', 'Сәйкестік (1–5)', 'Күй', 'Модель'])
        for row in rows:
            writer.writerow([safe_cell(row.get(key)) for key in
                             ('created_at', 'username', 'expected', 'transcript', 'stars', 'status', 'engine')])
    return Path(path)


def speech_report_html(rows, title=REPORT_TITLE, subtitle=''):
    rows = list(rows)
    scored = [r for r in rows if r.get('status') == 'scored' and r.get('stars') is not None]
    average = f"{sum(float(r['stars']) for r in scored) / len(scored):.2f}/5" if scored else 'Баға жоқ'
    body = []
    for row in rows:
        values = (str(row.get('created_at', ''))[:19].replace('T', ' '), row.get('username', ''),
                  row.get('expected', ''), row.get('transcript') or '—',
                  f"{row['stars']}/5" if row.get('stars') is not None else '—',
                  STATUS_NAMES.get(row.get('status'), row.get('status', '')))
        body.append('<tr>' + ''.join('<td>' + escape(str(v), quote=True) + '</td>' for v in values) + '</tr>')
    if not body:
        body.append('<tr><td colspan="6">Таңдалған кезеңде нәтиже жоқ.</td></tr>')
    models = sorted({str(r.get('engine', '')) for r in rows if r.get('engine') and r.get('status') != 'manual'})
    return f'''<!DOCTYPE html><html lang="kk"><head><meta charset="utf-8">
<title>{escape(str(title))}</title><style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #202642; font-size: 11pt; }}
  h1 {{font-size:20pt;color:#455CE9;}} table {{border-collapse:collapse;width:100%;}}
  th,td {{border:1px solid #DDDDED;padding:8px;text-align:left;vertical-align:top;}}
  th {{background:#EBEDFF;}} .meta {{color:#606780;}} </style></head><body>
<h1>{escape(str(title))}</h1><p>{escape(str(subtitle))}</p>
<p class="meta">Дайындалған уақыт: {escape(datetime.now().astimezone().isoformat(timespec='minutes'))}</p>
<p>Әрекет саны: {len(rows)} · Бағаланғаны: {len(scored)} · Орташа сәйкестік: {average}</p>
<table><thead><tr><th>Күні</th><th>Профиль</th><th>Сөз</th><th>Танылған мәтін / әрекет</th><th>Баға</th><th>Күй</th></tr></thead>
<tbody>{''.join(body)}</tbody></table>
<p class="meta">Жұлдыздар танылған мәтіннің сөзге сәйкестігін көрсетеді; бұл дыбыстың дұрыс айтылуы туралы диагноз емес.</p>
<p class="meta">Сөйлеуді тану моделі: {escape(', '.join(models) if models else 'Қолданылған жоқ')}</p></body></html>'''


def export_html(path, rows, title=REPORT_TITLE, subtitle=''):
    target = Path(path)
    target.write_text(speech_report_html(rows, title, subtitle), encoding='utf-8')
    return target


def export_pdf(path, rows, title=REPORT_TITLE, subtitle=''):
    """Use fresh reentrant Qt print objects; safe in a worker of the running GUI app."""
    from PySide6.QtCore import QMarginsF
    from PySide6.QtGui import QGuiApplication, QPageLayout, QPageSize, QTextDocument, QTextOption
    from PySide6.QtPrintSupport import QPrinter
    if QGuiApplication.instance() is None:
        raise RuntimeError('PDF жасау үшін SproutSpeak қосымшасын іске қосыңыз.')
    target = Path(path)
    # Printing to a sibling temporary file keeps an existing report intact on failure.
    fd, temporary = tempfile.mkstemp(prefix='.sproutspeak-report-', suffix='.pdf', dir=str(target.parent))
    os.close(fd)
    try:
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(temporary)
        printer.setPageSize(QPageSize(QPageSize.A4))
        printer.setPageMargins(QMarginsF(14, 14, 14, 14), QPageLayout.Millimeter)
        printer.setDocName(str(title))
        document = QTextDocument()
        option = document.defaultTextOption()
        option.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        document.setDefaultTextOption(option)
        document.setHtml(speech_report_html(rows, title, subtitle))
        document.print_(printer)
        with open(temporary, 'rb') as stream:
            if stream.read(5) != b'%PDF-':
                raise OSError('PDF файлы жасалмады.')
        os.replace(temporary, target)
        return target
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def show_export_dialog(parent, rows=(), title=REPORT_TITLE, subtitle='', on_saved=None, rows_provider=None):
    """Preview scoped results, select a format and save to an explicit local path."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout,
                                  QLabel, QPushButton, QTextBrowser, QVBoxLayout)
    # Protected callers supply a provider that verifies the current account and scope.
    # Load before constructing any preview so revoked access never displays cached rows.
    rows = [dict(row) for row in (rows_provider() if rows_provider else rows)]
    dialog = QDialog(parent)
    dialog.setWindowTitle('Есепті қарау және сақтау')
    dialog.resize(980, 720)
    layout = QVBoxLayout(dialog)
    from design_system import dialog_header
    dialog_header(dialog,'Есепті сақтау','Алдын ала қарап, өзіңізге қолайлы форматты таңдаңыз.','book')
    preview = QTextBrowser()
    preview.setObjectName('reportPreview')
    preview.setOpenLinks(False)
    preview.setOpenExternalLinks(False)
    preview.setHtml(speech_report_html(rows, title, subtitle))
    preview.setAccessibleName('Нәтиже есебінің алдын ала көрінісі')
    layout.addWidget(preview, 1)
    status = QLabel('Форматты таңдап, файлды компьютерге сақтаңыз.')
    status.setObjectName('reportExportStatus')
    status.setWordWrap(True)
    status.setTextFormat(Qt.PlainText)
    layout.addWidget(status)
    controls = QHBoxLayout()
    formats = QComboBox()
    formats.setObjectName('reportFormat')
    formats.setAccessibleName('Есеп форматы')
    for label, extension in [('PDF құжаты', 'pdf'), ('CSV кестесі', 'csv'), ('HTML есебі', 'html')]:
        formats.addItem(label, extension)
    save = QPushButton('Файлды сақтау')
    save.setObjectName('reportSave')
    close = QPushButton('Жабу')
    close.setObjectName('reportClose')
    controls.addWidget(formats); controls.addWidget(save); controls.addWidget(close)
    layout.addLayout(controls)

    def save_file():
        nonlocal rows
        extension = formats.currentData()
        path, _ = QFileDialog.getSaveFileName(dialog, 'Есепті сақтау', f'SproutSpeak-progress.{extension}',
                                             f'{extension.upper()} (*.{extension})')
        if not path:
            return
        if rows_provider:
            try:
                # The file picker is modal: access may be revoked while it is open.
                rows = [dict(row) for row in rows_provider()]
                preview.setHtml(speech_report_html(rows, title, subtitle))
            except Exception as error:
                rows = []
                preview.clear()
                status.setText(str(error) if isinstance(error, ValueError) else
                               'Есеп деректерін тексеру мүмкін болмады. Есепті қайта ашыңыз.')
                return
        if Path(path).suffix.casefold() != '.' + extension:
            path += '.' + extension
        try:
            if extension == 'csv': export_speech(path, rows)
            elif extension == 'pdf': export_pdf(path, rows, title, subtitle)
            else: export_html(path, rows, title, subtitle)
        except (OSError, RuntimeError, ValueError):
            status.setText('Файл сақталмады. Басқа папканы таңдап, қайта көріңіз.')
            return
        status.setText('Файл сақталды: ' + path)
        if on_saved:
            try:
                on_saved(path)
            except Exception:
                status.setText('Файл сақталды. Әрекет тарихын жаңарту мүмкін болмады.')

    save.clicked.connect(save_file)
    close.clicked.connect(dialog.accept)
    dialog.exec()
    return dialog
