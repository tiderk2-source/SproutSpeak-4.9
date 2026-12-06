"""Optional preparation games; never write scores or speech results."""
import random
from PySide6.QtCore import Qt,Signal
from PySide6.QtWidgets import QFrame,QVBoxLayout,QHBoxLayout,QPushButton,QLabel,QGridLayout

PICTURES={'үй':'🏠','ағаш':'🌳','қоян':'🐰','кірпі':'🦔','алма':'🍎','өрік':'🍑','жүзім':'🍇','күн':'☀️','ұшақ':'✈️','жұлдыз':'⭐','қалам':'🖊️','дәптер':'📓','кітап':'📚','су':'💧','гүл':'🌷','доп':'⚽','нан':'🍞','сүт':'🥛','алмұрт':'🍐','балық':'🐟','мысық':'🐈','ит':'🐕'}

class WordGame(QFrame):
    solved=Signal()
    def __init__(self,word,child=False,parent=None):
        super().__init__(parent);self.word=word.strip();self.child=child;self.done=False;self.selected=[]
        self.setObjectName('wordGame');self.setStyleSheet('''QFrame#wordGame{background:#FFFCF3;border:1px solid #DDDFC9;border-radius:20px;}
            QFrame#wordGame QLabel{background:transparent;color:#355647;font-size:17px;}
            QFrame#wordGame QPushButton{background:white;color:#355647;border:1px solid #C7D6BF;border-radius:13px;padding:8px 13px;min-height:25px;font-size:19px;}
            QFrame#wordGame QPushButton:focus,QFrame#wordGame QPushButton:hover{border:2px solid #7653B8;background:#F0EAF8;}
            QFrame#wordGame QPushButton:disabled{background:#E9F1DE;color:#47713D;}''')
        body=QVBoxLayout(self);body.setContentsMargins(16,12,16,12);body.setSpacing(8)
        self.tokens=self.word.split();self.match=child and self.word.casefold() in PICTURES
        title='Суретке сай сөзді тап' if self.match else 'Сөйлемді құрастыр' if len(self.tokens)>1 else 'Әріптерден сөз жина'
        top=QHBoxLayout();top.addWidget(QLabel(title),1);self.reset_button=QPushButton('Қайта');self.reset_button.clicked.connect(self.reset);top.addWidget(self.reset_button);body.addLayout(top)
        self.feedback=QLabel('');self.feedback.setWordWrap(True);self.feedback.setTextFormat(Qt.PlainText);body.addWidget(self.feedback)
        self.grid=QGridLayout();body.addLayout(self.grid);self.buttons=[]
        if self.match:
            self.feedback.setText(PICTURES[self.word.casefold()]+'   Суреттегі зат қалай аталады?')
            self.feedback.setStyleSheet('font-size:24px;')
            wrong=[w for w in PICTURES if w!=self.word.casefold()]
            choices=[self.word.casefold()]+random.Random(self.word).sample(wrong,2)
        else:
            choices=self.tokens if len(self.tokens)>1 else list(self.word)
            if len(choices)>12:choices=[self.word]
        self.choices=list(choices);random.Random(self.word+'game').shuffle(self.choices)
        if not self.match and self.choices==choices and len(choices)>1:self.choices=self.choices[1:]+self.choices[:1]
        for i,value in enumerate(self.choices):
            b=QPushButton(value.capitalize() if self.match else value);b.setAccessibleName(value)
            b.clicked.connect(lambda checked=False,i=i:self.choose(i));self.grid.addWidget(b,i//4,i%4);self.buttons.append(b)
        if not self.match:self.feedback.setText('Бөлшектерді ретімен бас. Содан кейін дауыстап айт.')
    def choose(self,index):
        if self.done or not 0<=index<len(self.buttons) or not self.buttons[index].isEnabled():return
        if self.match:
            if self.choices[index]!=self.word.casefold():self.feedback.setText('Тағы қарап көр. '+PICTURES[self.word.casefold()]);return
            self.done=True;self.feedback.setText('Таптың! Енді тыңдап, өзің айтып көр.');self.buttons[index].setEnabled(False);self.solved.emit();return
        self.selected.append(self.choices[index]);self.buttons[index].setEnabled(False)
        composed=(' ' if len(self.tokens)>1 else '').join(self.selected);self.feedback.setText(composed)
        if len(self.selected)==len(self.choices):
            self.done=composed==self.word
            self.feedback.setText(composed+('  ✓ Енді дауыстап айтып көр.' if self.done else '  · Қайта құрастырып көр.'))
            if self.done:self.solved.emit()
    def reset(self):
        self.done=False;self.selected=[]
        for b in self.buttons:b.setEnabled(True)
        self.feedback.setText(PICTURES[self.word.casefold()]+'   Суретке сай сөзді таңда.' if self.match else 'Бөлшектерді ретімен бас. Содан кейін дауыстап айт.')
