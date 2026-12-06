from PySide6.QtCore import QObject,QEvent,QTimer
from PySide6.QtWidgets import QWidget,QSizePolicy


class AdaptiveNavigation(QObject):
    def __init__(self,shell,vertical,header,nav,large_text=False):
        super().__init__(shell)
        self.shell,self.vertical,self.header=shell,vertical,header
        self.large_text=large_text;self.inline=False;self.pending=False
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.reflow)
        self.bar=QWidget(shell);self.bar.setLayout(nav)
        nav.setContentsMargins(0,0,0,0)
        self.bar.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Fixed)
        for i in range(nav.count()):
            button=nav.itemAt(i).widget()
            if button:button.setMinimumWidth(button.sizeHint().width())
        vertical.insertWidget(1,self.bar)
        shell.installEventFilter(self)

    def eventFilter(self,obj,event):
        if event.type() in (QEvent.Resize,QEvent.Show) and not self.pending:
            self.pending=True;self.timer.start(0)
        return False

    def reflow(self):
        self.pending=False
        controls=sum(self.header.itemAt(i).widget().sizeHint().width() for i in range(self.header.count())
                     if self.header.itemAt(i).widget() and self.header.itemAt(i).widget() is not self.bar)
        needed=controls+self.bar.sizeHint().width()+100
        inline=not self.large_text and self.shell.width()>=max(1000,needed)
        if inline==self.inline:return
        if inline:
            self.vertical.removeWidget(self.bar);self.header.insertWidget(1,self.bar)
        else:
            self.header.removeWidget(self.bar);self.vertical.insertWidget(1,self.bar)
        self.inline=inline
