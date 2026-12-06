import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu --disable-gpu-compositing')
os.environ.setdefault('QT_QUICK_BACKEND','software')
import unittest
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt,QUrl
from web_catalog import WebCatalog,CatalogPage
from web_review import ready,js

ROWS=[{'id':i,'word':('алма' if i==1 else 'қала '+str(i)),'letter':'А' if i==1 else 'Қ','emoji':'🍎' if i==1 else '🏙️','title':'Сөз','level':'Жеңіл'} for i in range(1,15)]
class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def setUp(self):
        self.b=WebCatalog(ROWS);self.b.resize(1000,700);self.b.show();ready(self.b)
    def tearDown(self):self.b.close();self.b.deleteLater();QTest.qWait(50)
    def test_local_cards_and_pagination(self):
        self.assertFalse(self.b.page.errors);self.assertEqual(js(self.b,'document.querySelectorAll(".word-card").length'),6)
        js(self.b,'document.getElementById("next").click()');self.assertEqual(js(self.b,'document.getElementById("page").textContent'),'2 / 3')
    def test_search_and_clear(self):
        js(self.b,'const s=document.getElementById("search");s.value="алма";s.dispatchEvent(new Event("input"))')
        self.assertEqual(js(self.b,'document.querySelectorAll(".word-card").length'),1)
        js(self.b,'document.getElementById("reset").click()');self.assertEqual(js(self.b,'document.querySelectorAll(".word-card").length'),6)
    def test_letter_filter_empty_result_and_keyboard(self):
        js(self.b,'document.getElementById("letter").value="А";document.getElementById("letter").dispatchEvent(new Event("input"))')
        events=[];self.b.activated.connect(events.append)
        js(self.b,'document.querySelector(".word-card").focus()');QTest.keyClick(self.b.view.focusProxy(),Qt.Key_Return);QTest.qWait(80)
        self.assertEqual(events,[1]);self.b.bridge.launch(9999);self.assertEqual(events,[1])
        js(self.b,'document.getElementById("search").value="zzz";document.getElementById("search").dispatchEvent(new Event("input"))')
        self.assertFalse(js(self.b,'document.getElementById("empty").hidden'))
    def test_compact_no_overflow_and_local_only(self):
        self.b.resize(500,650);QTest.qWait(100)
        self.assertTrue(js(self.b,'document.documentElement.scrollWidth <= innerWidth'))
        self.assertFalse(self.b.page.acceptNavigationRequest(QUrl('https://example.com'),CatalogPage.NavigationTypeLinkClicked,True))

    def test_quick_type_and_sound_filters_stay_in_sync(self):
        js(self.b,'document.querySelector("[data-kind=phrase]").click()')
        self.assertEqual(js(self.b,'document.getElementById("kind").value'),'phrase')
        self.assertFalse(js(self.b,'document.getElementById("empty").hidden'))
        js(self.b,'document.querySelector("[data-kind=word]").click();document.querySelector("[data-sound=Қ]").click()')
        self.assertEqual(js(self.b,'document.getElementById("letter").value'),'Қ')
        self.assertEqual(js(self.b,'document.getElementById("count").textContent'),'13 жаттығу')
        js(self.b,'document.getElementById("reset").click()')
        self.assertEqual(js(self.b,'document.querySelectorAll("[data-sound][aria-pressed=true]").length'),0)
        self.assertEqual(js(self.b,'document.querySelector("[data-kind][aria-pressed=true]").dataset.kind'),'')

if __name__=='__main__':unittest.main()
