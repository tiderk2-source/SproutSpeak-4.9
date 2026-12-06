"""QA helpers that exercise the real embedded renderer, not a substitute DOM."""
import time
from PySide6.QtTest import QTest
from web_journey import WebJourneyBoard


def js(board,script,timeout=6):
    replies=[];board.page.runJavaScript(script,replies.append);deadline=time.monotonic()+timeout
    while not replies and time.monotonic()<deadline:QTest.qWait(20)
    if not replies:raise AssertionError('Embedded page did not respond')
    return replies[0]


def ready(board,timeout=15):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if board.ready and js(board,'Boolean(window.sproutReady)'):
            QTest.qWait(180);return
        QTest.qWait(50)
    raise AssertionError('Embedded journey did not become ready: '+str(board.page.errors))


def visible_scenes(widget):
    from web_catalog import WebCatalog
    return [b for cls in (WebJourneyBoard,WebCatalog) for b in widget.findChildren(cls) if b.isVisible()]


def select(board,index):
    ready(board);js(board,"document.querySelector('[data-index=\"%s\"]').click()"%index);QTest.qWait(70)


def launch(board):
    ready(board);js(board,"document.getElementById('launch').click()");QTest.qWait(150)
