import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import unittest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication,QLabel
from PySide6.QtTest import QTest
from ui_help import InfoButton


class HelpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def test_keyboard_opens_complete_plain_text_and_escape_closes(self):
        message='Дауыс осы компьютерде өңделеді. <b>Бұл мәтін.</b>'
        button=InfoButton(message,'Дауыс туралы');button.show();button.setFocus()
        QTest.keyClick(button,Qt.Key_Return);QTest.qWait(20)
        dialog=button.dialog;self.assertTrue(dialog.isVisible())
        copy=dialog.findChild(QLabel);self.assertEqual(copy.text(),message)
        self.assertEqual(copy.textFormat(),Qt.PlainText)
        QTest.keyClick(dialog,Qt.Key_Escape);QTest.qWait(20)
        self.assertIsNone(self.qt.activeModalWidget());button.close()


if __name__=='__main__':unittest.main()
