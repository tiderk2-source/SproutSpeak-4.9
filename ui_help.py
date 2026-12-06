"""Small, keyboard-accessible explanations without permanent paragraphs."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton, QWidget, QHBoxLayout, QLabel, QDialog, QVBoxLayout, QScrollArea


class InfoButton(QPushButton):
    def __init__(self, message, title='Қосымша ақпарат', parent=None):
        super().__init__('ⓘ', parent)
        self.message, self.title = str(message), title
        self.setObjectName('infoHelp'); self.setFixedSize(34, 34)
        self.setCursor(Qt.PointingHandCursor); self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName(title); self.setAccessibleDescription(self.message); self.setToolTip(self.message)
        self.setStyleSheet('QPushButton#infoHelp{min-width:30px;max-width:30px;min-height:30px;max-height:30px;padding:0;border:1px solid #BCCDC7;border-radius:15px;background:#F4F7EF;color:#315F63;font-size:19px;} QPushButton#infoHelp:hover,QPushButton#infoHelp:focus{background:#E0ECE5;border:2px solid #315F63;}')
        self.clicked.connect(self.show_help)

    def show_help(self):
        dialog=QDialog(self.window()); dialog.setWindowTitle(self.title); dialog.resize(440,230)
        dialog.setStyleSheet('QDialog{background:#FFFCF6;color:#29494B;} QLabel{color:#29494B;font:17px "Segoe UI";background:transparent;} QPushButton{background:#2F6066;color:white;padding:10px;border:0;border-radius:10px;} QScrollArea{border:0;background:transparent;}')
        layout=QVBoxLayout(dialog);layout.setContentsMargins(22,20,22,20)
        scroll=QScrollArea();scroll.setWidgetResizable(True)
        copy=QLabel(self.message);copy.setTextFormat(Qt.PlainText);copy.setWordWrap(True);copy.setAlignment(Qt.AlignTop)
        copy.setTextInteractionFlags(Qt.TextSelectableByMouse);scroll.setWidget(copy);layout.addWidget(scroll)
        close=QPushButton('Түсінікті');close.clicked.connect(dialog.accept);layout.addWidget(close)
        close.setDefault(True);dialog.finished.connect(lambda:self.setFocus())
        dialog.setAttribute(Qt.WA_DeleteOnClose);self.dialog=dialog;dialog.open()

    def keyPressEvent(self,event):
        if event.key() in (Qt.Key_Return,Qt.Key_Enter):self.click();event.accept()
        else:super().keyPressEvent(event)


def help_hint(message, title='Қосымша ақпарат'):
    item=QWidget();box=QHBoxLayout(item);box.setContentsMargins(0,0,0,0);box.setSpacing(6)
    caption=QLabel(title);caption.setTextFormat(Qt.PlainText);caption.setWordWrap(True)
    caption.setObjectName('muted');box.addWidget(caption);box.addWidget(InfoButton(message,title));box.addStretch()
    return item
