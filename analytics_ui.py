from ui_help import help_hint
"""Native progress charts, explainable recommendations and decision comparison."""
from html import escape
import json

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog,
    QGridLayout, QHBoxLayout, QHeaderView, QLabel, QPushButton, QSpinBox,
    QTabWidget, QTableWidget, QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget)

from design_system import card,Emblem,heading,dialog_header
from journey_widgets import AdaptivePair

from learning_analytics import (CRITERIA, DEFAULT_WEIGHTS, LIMITATION,
                                analyze_profile, load_profile_history)


def text(value, name=''):
    item = QLabel(str(value)); item.setWordWrap(True); item.setTextFormat(Qt.PlainText)
    item.setObjectName(name)
    return item


def button(value, callback):
    item = QPushButton(value)
    item.clicked.connect(lambda checked=False: callback())
    return item


def data_table(headers):
    item = QTableWidget(0, len(headers))
    item.setHorizontalHeaderLabels(headers)
    item.setEditTriggers(QAbstractItemView.NoEditTriggers)
    item.setSelectionBehavior(QAbstractItemView.SelectRows)
    item.setSelectionMode(QAbstractItemView.SingleSelection)
    item.verticalHeader().hide()
    item.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    item.setMinimumHeight(220)
    item.setAlternatingRowColors(True)
    item.setShowGrid(False)
    return item


def fill_table(widget, rows):
    widget.setRowCount(len(rows))
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            item = QTableWidgetItem(str(value))
            item.setToolTip(str(value))
            widget.setItem(i, j, item)
    widget.resizeRowsToContents()
    for row in range(widget.rowCount()):widget.setRowHeight(row,max(widget.rowHeight(row),widget.fontMetrics().height()+20))


class BarChart(QWidget):
    """Compact native chart with accessible text for each plotted value."""
    def __init__(self, title, maximum=None, parent=None):
        super().__init__(parent)
        self.title, self.maximum, self.series = title, maximum, []
        self.setMinimumHeight(250)
        self.setAccessibleName(title)

    def set_series(self, values):
        self.series = list(values)
        self.setAccessibleDescription('; '.join(f'{label}: {value:g}' for label, value in self.series)
                                      or 'Таңдалған кезеңде дерек жоқ.')
        self.update()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor('#FFFFFF'))
        p.setPen(QColor('#202642')); font = QFont('Segoe UI', 12); font.setBold(True)
        p.setFont(font); p.drawText(QRectF(14, 10, self.width()-28, 38), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap, self.title)
        if not self.series:
            font.setBold(False); p.setFont(font)
            p.drawText(self.rect(), Qt.AlignCenter, 'Таңдалған кезеңде дерек жоқ')
            return
        plot = QRectF(48, 55, max(1, self.width()-70), max(1, self.height()-108))
        maximum = self.maximum or max(1, max(value for _, value in self.series))
        font.setBold(False); font.setPointSize(10); p.setFont(font)
        for i in range(6):
            y = plot.bottom() - plot.height()*i/5
            p.setPen(QPen(QColor('#DCE5E1'), 1)); p.drawLine(int(plot.left()), int(y), int(plot.right()), int(y))
            p.setPen(QColor('#53655E'))
            p.drawText(QRectF(0, y-9, 40, 18), Qt.AlignRight | Qt.AlignVCenter, f'{maximum*i/5:g}')
        slot = plot.width()/len(self.series)
        tick_step = max(1, (len(self.series)+6)//7)
        for index, (label, value) in enumerate(self.series):
            height = plot.height()*min(maximum, max(0,value))/maximum
            rect = QRectF(plot.left()+slot*index+slot*.18, plot.bottom()-height, slot*.64, height)
            p.setPen(Qt.NoPen); p.setBrush(QColor('#355F72')); p.drawRoundedRect(rect, 3, 3)
            p.setPen(QColor('#202642'))
            if len(self.series) <= 10:
                p.drawText(QRectF(rect.left()-8, rect.top()-22, rect.width()+16, 20), Qt.AlignCenter, f'{value:g}')
            if index % tick_step == 0:
                p.drawText(QRectF(plot.left()+slot*index-12, plot.bottom()+9, slot+24, 28), Qt.AlignHCenter|Qt.AlignTop, label)


class AnalyticsView(QWidget):
    def __init__(self, app, user_id=None):
        super().__init__()
        self.app = app; self.actor = app.db.current(app.actor)
        # Blocks guests/admins before any protected data is loaded.
        app.db.result_scope(self.actor, self.actor.get('id'))
        self.history = None; self.analysis = None; self.snapshots = []
        layout = QVBoxLayout(self); layout.setContentsMargins(6,6,6,12); layout.setSpacing(16)
        layout.addWidget(text('Прогресс және келесі жаттығу', 'title'))
        filters = QGridLayout()
        self.profile = QComboBox(); self.profile.setAccessibleName('Талдау профилі')
        people = [self.actor]
        if app.db.permissions(self.actor, 'all_results') or app.db.permissions(self.actor, 'links'):
            people += app.db.users_for(self.actor)
        elif app.db.permissions(self.actor, 'family'):
            people += app.db.children(self.actor)
        seen = set()
        for person in people:
            if person['id'] in seen: continue
            seen.add(person['id'])
            self.profile.addItem(person.get('display_name') or person['username'], person['id'])
        if user_id is not None:
            app.db.result_scope(self.actor, user_id)
            selected = self.profile.findData(user_id)
            if selected < 0: raise ValueError('Профиль талдау тізімінде жоқ.')
            self.profile.setCurrentIndex(selected)
        self.period = QComboBox(); self.period.setAccessibleName('Талдау кезеңі')
        for title, days in [('Соңғы 7 күн',7),('Соңғы 30 күн',30),('Соңғы 90 күн',90),('Қолжетімді барлық кезең',None)]:
            self.period.addItem(title,days)
        self.period.setCurrentIndex(1)
        filters.addWidget(self.profile,0,0);filters.addWidget(self.period,0,1);filters.addWidget(button('Жаңарту',self.reload),0,2)
        layout.addLayout(filters)
        self.status = text('','muted'); layout.addWidget(self.status)
        self.tabs = QTabWidget(); layout.addWidget(self.tabs)
        self.build_progress(); self.build_comparison(); self.build_recommendation(); self.build_history()
        layout.addWidget(help_hint(LIMITATION,'Талдау шектеулері'))
        self.profile.currentIndexChanged.connect(self.reload)
        self.period.currentIndexChanged.connect(self.recalculate)
        self.reload()

    def build_progress(self):
        page=QWidget(); layout=QVBoxLayout(page)
        self.summary=text('','banner'); layout.addWidget(self.summary)
        self.daily_chart=BarChart('Әр күндегі әрекет саны · соңғы 14 белсенді күн')
        self.letter_chart=BarChart('Әріп бойынша орташа сәйкестік · алғашқы 12 әріп · 1–5',maximum=5)
        left,left_box=card();left_box.addWidget(self.daily_chart)
        right,right_box=card();right_box.addWidget(self.letter_chart)
        layout.addWidget(AdaptivePair(left,right,(1,1),760))
        self.daily_table=data_table(['Күні','Дауыс','Дауыссыз','Қайталау','Орташа баға'])
        self.daily_table.setAccessibleName('Күндер бойынша прогресс кестесі')
        layout.addWidget(self.daily_table)
        self.tabs.addTab(page,'Прогресс')

    def build_comparison(self):
        page=QWidget();layout=QVBoxLayout(page);layout.setSpacing(18)
        controls,body=card('Таңдау критерийлері',tone='tintCard')
        grid=QGridLayout();self.weights={}
        for i,(key,(title,explanation)) in enumerate(CRITERIA.items()):
            spin=QSpinBox();spin.setRange(0,100);spin.setValue(DEFAULT_WEIGHTS[key]);spin.setAccessibleName(title+' салмағы');spin.setToolTip(explanation)
            self.weights[key]=spin;grid.addWidget(text(title),i,0);grid.addWidget(spin,i,1);spin.valueChanged.connect(self.recalculate)
        body.addLayout(grid);self.formula=text('','muted');body.addWidget(self.formula)
        body.addWidget(button('Критерийлер қалай есептеледі?',self.explain_method))
        ranked,box=card('Ұсынылған кезек')
        self.comparison=data_table(['Сөз','Ұсыным ұпайы','Қажеттілік','Үзіліс','Жеңілдік','Жаңа'])
        for i in range(2,6):self.comparison.setColumnHidden(i,True)
        self.comparison.setMaximumHeight(320);self.comparison.horizontalHeader().setHighlightSections(False)
        self.comparison.setAccessibleName('Жаттығуларды критерийлер бойынша салыстыру');box.addWidget(self.comparison)
        self.details=text('Жаттығуды таңдаңыз.','muted');box.addWidget(self.details);self.comparison.itemSelectionChanged.connect(self.show_selected)
        layout.addWidget(AdaptivePair(controls,ranked,(4,6),820,compact_first='left'))
        self.save_button=button('Осы талдауды сақтау',self.save_analysis);self.save_button.setObjectName('primary');layout.addWidget(self.save_button)
        self.tabs.addTab(page,'Салыстыру')

    def build_recommendation(self):
        page=QWidget();layout=QVBoxLayout(page)
        rec,body=card(tone='tintCard');body.addWidget(Emblem('sprout',size=110),0,Qt.AlignHCenter)
        self.rec_title=text('','title');self.rec_reason=text('');self.rec_confidence=text('','muted')
        for item in [self.rec_title,self.rec_reason,self.rec_confidence]:body.addWidget(item)
        self.start_button=button('Ұсынылған жаттығуды ашу',self.start_recommended);self.start_button.setObjectName('primary');body.addWidget(self.start_button)
        self.rec_action_hint=text('','muted');body.addWidget(self.rec_action_hint);layout.addWidget(rec)
        layout.addWidget(help_hint('Ұсыным сақталған оқу тарихы мен таңдалған критерийлерден есептеледі. Бұл AI болжамы емес.','Ұсыным қалай жасалады?'))
        layout.addStretch();self.tabs.addTab(page,'Ұсыным')

    def build_history(self):
        page=QWidget(); layout=QVBoxLayout(page)
        self.saved_status=text(''); layout.addWidget(self.saved_status)
        controls=QHBoxLayout()
        controls.addWidget(button('Таңдалған талдауды қарау',self.open_saved))
        controls.addWidget(button('Тарихты жаңарту',self.refresh_history))
        layout.addLayout(controls)
        self.saved_table=data_table(['Күні','Профиль','Ұсыным'])
        self.saved_table.setAccessibleName('Сақталған талдау тарихы'); layout.addWidget(self.saved_table)
        self.tabs.addTab(page,'Талдау тарихы')

    def reload(self):
        try:
            self.history=load_profile_history(self.app.db,self.app.actor,self.profile.currentData())
            self.recalculate(); self.refresh_history()
        except Exception as error:
            # Never leave another profile's stale results visible after a permission error.
            self.history=None; self.analysis=None
            self.clear_results()
            self.status.setText(str(error) if isinstance(error,ValueError) else 'Деректерді алу мүмкін болмады. Қосылымды тексеріңіз.')

    def clear_results(self):
        for table in [self.daily_table,self.comparison,self.saved_table]: table.setRowCount(0)
        self.daily_chart.set_series([]); self.letter_chart.set_series([])
        self.summary.setText('Дерек жоқ'); self.rec_title.setText('Ұсыным қолжетімсіз')
        self.rec_reason.clear(); self.rec_confidence.clear(); self.rec_action_hint.clear(); self.details.clear(); self.formula.clear()
        self.saved_status.clear(); self.snapshots=[]
        self.save_button.setEnabled(False); self.start_button.setEnabled(False)

    def recalculate(self):
        if self.history is None: return
        try:
            self.app.db.result_scope(self.app.actor,self.profile.currentData())
            result=analyze_profile(self.history,{k:s.value() for k,s in self.weights.items()},self.period.currentData())
        except Exception as error:
            self.analysis=None; self.clear_results()
            self.status.setText(str(error) if isinstance(error,ValueError) else 'Талдауды жаңарту мүмкін болмады.')
            return
        self.analysis=result; summary=result['summary']; rec=result['recommendation']
        self.status.clear();self.status.setToolTip('Графиктер таңдалған кезеңді, ұсыным толық оқу тарихын пайдаланады.')
        mean='—' if summary['mean_stars'] is None else str(summary['mean_stars'])+'/5'
        self.summary.setText(f"Дауыс: {summary['voice_attempts']} · Бағаланған: {summary['scored_attempts']} · "
                             f"Орташа сәйкестік: {mean}\nДауыссыз: {summary['manual_attempts']} жаттығу · {summary['manual_repetitions']} қайталау")
        self.daily_chart.set_series([(r['date'][5:],r['voice']+r['manual']) for r in summary['daily'][-14:]])
        self.letter_chart.set_series([(r['letter'],r['mean_stars']) for r in summary['letters'][:12]])
        fill_table(self.daily_table,[(r['date'],r['voice'],r['manual'],r['repetitions'],r['mean_stars'] if r['mean_stars'] is not None else '—')
                                    for r in reversed(summary['daily'])])
        self.formula.setText('Нақты салмақтар: '+' · '.join(f"{CRITERIA[k][0]} {v*100:.1f}%" for k,v in result['normalized_weights'].items()))
        fill_table(self.comparison,[(r['word'],f"{r['score']:.1f}/100",*[f"{r['criteria'][k]:.2f}" for k in CRITERIA]) for r in result['ranked']])
        if result['ranked']: self.comparison.selectRow(0)
        else: self.details.setText('Қолжетімді жаттығу жоқ.')
        self.rec_title.setText(rec['title']); self.rec_reason.setText(rec['explanation']); self.rec_confidence.setText(rec['confidence'])
        self.start_button.setEnabled(rec.get('exercise_id') is not None and self.profile.currentData()==self.app.actor.get('id'))
        if self.profile.currentData()!=self.app.actor.get('id'):
            self.rec_action_hint.setText('Бала режиміне «Менің балаларым» бөлімінен кіріңіз.'
                if self.app.db.permissions(self.actor,'family') else
                'Бұл — басқа профильдің нәтижесі. Жаттығуды сол профильдің иесі өз аккаунтында бастайды.')
        else:
            self.rec_action_hint.setText('Алдымен жоғарыдағы ұсынымды орындаңыз.' if rec.get('exercise_id') is None else '')
        self.save_button.setEnabled(True)

    def show_selected(self):
        if not self.analysis: return
        index=self.comparison.currentRow()
        if not 0<=index<len(self.analysis['ranked']): return
        row=self.analysis['ranked'][index]
        parts=' + '.join(f"{row['contributions'][k]:.1f}" for k in CRITERIA)
        evidence=(f"{row['scored_attempts']} бағаланған әрекет; орташа {row['mean_stars']}/5" if row['scored_attempts'] else
                  'Бағаланған дауыс жоқ: қажеттілік бейтарап 0,5 деп алынды')
        self.details.setText(f"{row['word'].capitalize()}: {parts} = {row['score']:.1f}/100. {evidence}. "
                             f"Соңғы әрекет: {row['last_date'] or 'жоқ'}. Тең ұпайда жаттығу ID реті қолданылады.")

    def explain_method(self):
        dialog=QDialog(self); dialog.setWindowTitle('Салыстыру ережелері'); dialog.resize(620,450)
        layout=dialog_header(dialog,'Салыстыру ережелері','Ұпай қалай есептеледі?','chart')
        for title, explanation in CRITERIA.values(): layout.addWidget(text(title+': '+explanation))
        layout.addWidget(text('Салмақтар қосындысына бөлініп, 100%-ға келтіріледі. '
                              'Өткен кезеңді өзгерту деректерді және таңдауды өзгертеді. '
                              'Қолмен қайталау сөйлеу дәлдігі туралы баға болып есептелмейді.'))
        layout.addWidget(button('Түсінікті',dialog.accept)); dialog.exec()

    def save_analysis(self):
        if not self.analysis: return
        try:
            self.app.db.save_analysis(self.app.actor,self.profile.currentData(),self.analysis)
        except Exception as error:
            self.status.setText(str(error) if isinstance(error,ValueError) else 'Талдау сақталмады. Қайта көріңіз.'); return
        self.status.setText('Талдау сақталды. Оны «Талдау тарихы» бөлімінен аша аласыз.')
        self.refresh_history()

    def refresh_history(self):
        try:
            self.snapshots=self.app.db.analyses_for(self.app.actor,self.profile.currentData(),limit=20)
            rows=[]
            for item in self.snapshots:
                payload=item.get('payload',{})
                if isinstance(payload,str): payload=json.loads(payload)
                rows.append((str(item.get('created_at',''))[:19].replace('T',' '),payload.get('profile_name',''),
                             payload.get('recommendation',{}).get('title','Талдау')))
            fill_table(self.saved_table,rows)
            self.saved_status.setText('Соңғы 20 сақталған талдау.' if rows else 'Бұл профиль үшін сақталған талдау әзірге жоқ.')
        except Exception:
            self.snapshots=[]; self.saved_table.setRowCount(0); self.saved_status.setText('Талдау тарихын алу мүмкін болмады.')

    def open_saved(self):
        index=self.saved_table.currentRow()
        if not 0<=index<len(self.snapshots): self.saved_status.setText('Алдымен талдауды таңдаңыз.'); return
        # Revalidate scope at the moment of opening, including revoked therapist access.
        try: self.app.db.result_scope(self.app.actor,self.profile.currentData())
        except Exception: self.reload(); return
        payload=self.snapshots[index].get('payload',{})
        if isinstance(payload,str): payload=json.loads(payload)
        dialog=QDialog(self); dialog.setWindowTitle('Сақталған талдау'); dialog.resize(850,650)
        layout=QVBoxLayout(dialog); view=QTextBrowser(); view.setOpenLinks(False)
        rec=payload.get('recommendation',{})
        html=f"<h2>{escape(str(payload.get('profile_name','')))}</h2><p>{escape(str(payload.get('generated_at','')))}</p>"
        html+=f"<h3>{escape(str(rec.get('title','')))}</h3><p>{escape(str(rec.get('explanation','')))}</p>"
        html+='<p>Сақталған салмақтар: '+escape(' · '.join(f'{CRITERIA.get(k,(k,))[0]} {float(v)*100:.1f}%' for k,v in payload.get('normalized_weights',{}).items()))+'</p>'
        html+='<table border="1" cellpadding="6"><tr><th>Сөз</th><th>Басымдық</th></tr>'
        for row in payload.get('ranked',[])[:50]:
            html+='<tr><td>'+escape(str(row.get('word','')))+'</td><td>'+escape(str(round(row.get('score',0),2)))+'/100</td></tr>'
        html+='</table><p>'+escape(str(payload.get('limitation',LIMITATION)))+'</p>'
        view.setHtml(html); layout.addWidget(view); layout.addWidget(button('Жабу',dialog.accept)); dialog.exec()

    def start_recommended(self):
        if not self.analysis or self.profile.currentData()!=self.app.actor.get('id'): return
        exercise_id=self.analysis['recommendation'].get('exercise_id')
        exercise=next((e for e in self.app.db.visible_exercises(self.app.actor) if e['id']==exercise_id),None)
        if exercise: self.app.show_page('practice',exercise)


def build(app, arg=None):
    return AnalyticsView(app, arg)
