import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import unittest
from PySide6.QtWidgets import QApplication
from learning_games import WordGame

class GameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.qt=QApplication.instance() or QApplication([])
    def test_wrong_choice_does_not_complete_or_emit(self):
        game=WordGame('үй',True);events=[];game.solved.connect(lambda:events.append(True))
        game.choose(next(i for i,w in enumerate(game.choices) if w!='үй'))
        self.assertFalse(game.done);self.assertEqual(events,[])
        game.choose(game.choices.index('үй'));game.choose(game.choices.index('үй'))
        self.assertTrue(game.done);self.assertEqual(events,[True])
    def test_sentence_order_and_reset(self):
        game=WordGame('Сәлеметсіз бе!');events=[];game.solved.connect(lambda:events.append(True))
        for i in range(len(game.buttons)):game.choose(i)
        self.assertFalse(game.done)
        game.reset()
        for word in game.word.split():game.choose(next(i for i,w in enumerate(game.choices) if w==word and game.buttons[i].isEnabled()))
        self.assertTrue(game.done);self.assertEqual(events,[True])
    def test_repeated_letters_use_distinct_tiles(self):
        game=WordGame('алма')
        for word in 'алма':game.choose(next(i for i,w in enumerate(game.choices) if w==word and game.buttons[i].isEnabled()))
        self.assertTrue(game.done)
        game.reset();self.assertFalse(game.done);self.assertTrue(all(b.isEnabled() for b in game.buttons))
    def test_unknown_child_word_uses_letter_game(self):
        game=WordGame('ұя',True);self.assertFalse(game.match);self.assertEqual(sorted(game.choices),sorted('ұя'))

if __name__=='__main__':unittest.main()
