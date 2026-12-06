import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu --disable-gpu-compositing')
import unittest
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtSvg import QSvgRenderer
from story_branches import BRANCHES,source_key
from learning_content import STORIES,CHILD_CHAPTERS,story_by_id
from world_rewards import REWARDS,unlocked
from web_journey import WebJourneyBoard
from web_review import ready,js,select

class BranchContentTests(unittest.TestCase):
    def test_three_stories_have_two_distinct_complete_paths(self):
        self.assertEqual(set(BRANCHES),{'cafe','shop','street'})
        for key,branch in BRANCHES.items():
            self.assertEqual(len(branch['options']),2)
            sequences=[]
            for choice,details in branch['options'].items():
                tasks=details.get('tasks',story_by_id(key)[4][1:])
                self.assertEqual(len(tasks),3);self.assertEqual(len(details['partner']),4)
                self.assertTrue(all(letter.casefold() in text.casefold() for cue,text,letter in tasks))
                sequences.append([text for cue,text,letter in tasks])
                self.assertEqual(source_key(key,choice,0),'story:'+key+':0')
            self.assertNotEqual(*sequences)
    def test_world_rewards_only_follow_completed_chapters(self):
        self.assertEqual(unlocked({}),[])
        self.assertEqual(unlocked({'kids-home':2,'kids-sky':3,'cafe':4}),['kids-sky'])
        self.assertEqual(len(unlocked({k:3 for k in REWARDS})),6)
        self.assertEqual(set(REWARDS),{c[0] for c in CHILD_CHAPTERS})
    def test_each_reward_is_valid_local_svg(self):
        for name,title,message in REWARDS.values():
            path=Path(__file__).with_name('assets')/'scenes'/'rewards'/(name+'.svg')
            self.assertTrue(QSvgRenderer(str(path)).isValid());self.assertTrue(title and message)

class GrowingWorldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def board(self,progress=None,preview=False):
        b=WebJourneyBoard(CHILD_CHAPTERS,progress,child=True,preview=preview)
        b.resize(1000,600);b.show();ready(b);self.addCleanup(b.close);return b
    def test_partial_progress_does_not_unlock_art(self):
        b=self.board({'kids-home':2,'kids-forest':3})
        self.assertEqual(js(b,'document.querySelectorAll(".world-gift:not([hidden])").length'),1)
        self.assertIn('Орман достары',js(b,'document.querySelector(".world-gift:not([hidden])").alt'))
        self.assertFalse(b.page.errors)
    def test_progress_survives_new_view_and_guest_gets_no_gifts(self):
        progress={key:3 for key in REWARDS}
        for preview,expected in [(False,6),(True,0),(False,6)]:
            b=self.board(progress,preview)
            self.assertEqual(js(b,'document.querySelectorAll(".world-gift:not([hidden])").length'),expected)
    def test_unlocked_assets_fit_and_respect_reduced_motion(self):
        b=self.board({key:3 for key in REWARDS})
        for width in (650,950,1280):
            b.resize(width,600)
            for _ in range(40):
                if js(b,"innerWidth")==width:break
                QTest.qWait(50)
            self.assertEqual(js(b,"innerWidth"),width)
            QTest.qWait(700)
            self.assertTrue(js(b,'document.documentElement.scrollWidth<=innerWidth'))
            self.assertTrue(js(b,'Array.from(document.querySelectorAll(".world-gift")).every(i=>{const r=i.getBoundingClientRect();return r.top>=0&&r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})'))
        b.set_reduced(True);QTest.qWait(50)
        self.assertEqual(js(b,'getComputedStyle(document.querySelector(".world-gift")).animationName'),'none')
        b.set_reduced(False);b.hide();QTest.qWait(50)
        self.assertEqual(js(b,'getComputedStyle(document.querySelector(".world-gift")).animationName'),'none')
    def test_rewards_are_non_interactive_and_keep_navigation(self):
        b=self.board({'kids-home':3});events=[];b.activated.connect(events.append)
        select(b,4);js(b,'document.getElementById("launch").click()');QTest.qWait(40)
        self.assertEqual(events,[4]);self.assertEqual(js(b,'getComputedStyle(document.querySelector(".world-gift")).pointerEvents'),'none')

if __name__=='__main__':unittest.main()
