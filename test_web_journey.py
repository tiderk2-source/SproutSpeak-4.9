import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu --disable-gpu-compositing')
os.environ.setdefault('QT_QUICK_BACKEND','software')
import unittest
from PySide6.QtCore import Qt,QPoint,QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from web_journey import WebJourneyBoard,LocalPage
from web_review import ready,js,select,launch
from learning_content import CHILD_CHAPTERS,STORIES


class WebJourneyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def setUp(self):self.boards=[]
    def tearDown(self):
        for b in self.boards:b.close();b.deleteLater()
        QTest.qWait(60)
    def board(self,child=True,preview=False,width=1100,height=470):
        b=WebJourneyBoard(CHILD_CHAPTERS if child else STORIES,child=child,preview=preview)
        self.boards.append(b);b.resize(width,height);b.show();ready(b);return b
    def test_renderer_loads_local_art_without_console_errors(self):
        b=self.board();self.assertEqual(js(b,'document.querySelectorAll(".stop").length'),6)
        self.assertFalse(b.page.errors)
        self.assertIn('forest-world',js(b,'getComputedStyle(document.querySelector(".art")).backgroundImage'))
    def test_dom_selection_updates_native_state_and_mission(self):
        b=self.board();select(b,2);self.assertEqual(b.current,2)
        self.assertEqual(js(b,'document.getElementById("mission-title").textContent'),CHILD_CHAPTERS[2][1])
        self.assertEqual(js(b,'document.querySelectorAll("[aria-pressed=true]").length'),1)
    def test_launch_dispatches_only_current_valid_index(self):
        b=self.board();events=[];b.activated.connect(events.append);select(b,4);launch(b)
        self.assertEqual(events,[4]);b.bridge.choose(-1);b.bridge.choose(999);self.assertEqual(b.current,4)
    def test_keyboard_can_select_real_dom_button(self):
        b=self.board();js(b,'document.querySelector("[data-index=\\\"1\\\"]").focus()')
        QTest.keyClick(b.view.focusProxy(),Qt.Key_Return);QTest.qWait(80);self.assertEqual(b.current,1)
    def test_reduced_motion_and_hidden_state_stop_animations(self):
        b=self.board();b.set_reduced(True);QTest.qWait(60)
        self.assertEqual(js(b,'getComputedStyle(document.querySelector(".sparkles i")).animationName'),'none')
        b.hide();QTest.qWait(60);self.assertTrue(b.bridge.payload['suspended'])
        b.show();QTest.qWait(60);self.assertFalse(b.bridge.payload['suspended'])
    def test_guest_explains_registration_and_has_no_voice_controls(self):
        b=self.board(preview=True)
        self.assertIn('аккаунтпен',js(b,'document.getElementById("footnote").textContent'))
        self.assertEqual(js(b,'document.getElementById("launch-text").textContent'),'Танысып көрейік')
        self.assertNotIn('microphone',b.bridge.state)
    def test_adult_uses_ten_real_story_choices(self):
        b=self.board(False);self.assertEqual(js(b,'document.querySelectorAll(".episode").length'),10)
        select(b,9);self.assertEqual(b.current,9);self.assertEqual(js(b,'document.getElementById("mission-title").textContent'),STORIES[9][1])
    def test_compact_scenes_have_no_document_horizontal_overflow(self):
        for child in (True,False):
            for width in (650,950,1200):
                b=self.board(child,width=width,height=550 if width==650 else 470)
                self.assertTrue(js(b,'document.documentElement.scrollWidth <= innerWidth'))
                self.assertTrue(js(b,'(()=>{const r=document.getElementById("launch").getBoundingClientRect();return r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight})()'))
    def test_untrusted_content_is_text_not_html(self):
        b=self.board();b.bridge.payload['items'][0]['title']='<img src=x onerror=alert(1)>';b.bridge.changed.emit();QTest.qWait(50)
        self.assertEqual(js(b,'document.getElementById("mission-title").children.length'),0)
    def test_navigation_cannot_leave_local_scene(self):
        b=self.board();self.assertFalse(b.page.acceptNavigationRequest(QUrl('https://example.com'),LocalPage.NavigationTypeLinkClicked,True))


if __name__=='__main__':unittest.main()
