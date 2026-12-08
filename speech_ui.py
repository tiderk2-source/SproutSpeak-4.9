"""Explicit, bounded microphone recording and non-blocking local recognition."""
import tempfile
import time
import wave
import json
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import Qt, QSize, QThread, QTimer, Signal, Slot
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent
from PySide6.QtWidgets import QApplication, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget, QComboBox
from db import DatabaseError
from speech_engine import analyze_file, model_ready


class Recognition(QThread):
    ready = Signal(dict)
    failed = Signal(str)

    def __init__(self, path, expected, parent):
        super().__init__(parent)
        self.path, self.expected = path, expected

    def run(self):
        process = None
        try:
            process = subprocess.Popen([sys.executable, '-B', str(Path(__file__).with_name('speech_worker.py'))],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            payload = json.dumps({'path': self.path, 'expected': self.expected}).encode('utf-8')
            deadline = time.monotonic() + 120
            while True:
                if self.isInterruptionRequested():
                    return
                if time.monotonic() >= deadline:
                    raise ValueError('Дауыс өңдеу ұзаққа созылды. Қысқа сөзбен қайта көріңіз.')
                try:
                    output, _ = process.communicate(input=payload, timeout=.15)
                    break
                except subprocess.TimeoutExpired:
                    payload = None
            if process.returncode or len(output) > 20000:
                raise ValueError('Дауыс өңделмеді. Қайта көріңіз.')
            result = json.loads(output.decode('utf-8'))
            if result.get('error'):
                raise ValueError(result['error'])
            if not self.isInterruptionRequested():
                self.ready.emit(result['result'])
        except ValueError as error:
            self.failed.emit(str(error))
        except Exception:
            self.failed.emit('Дауыс өңделмеді. Қайта көріңіз; мәселе қайталанса, ересекке хабарласыңыз.')
        finally:
            if process and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait()
            Path(self.path).unlink(missing_ok=True)


class SpeechPanel(QWidget):
    evaluated = Signal(dict)
    recording_changed = Signal(bool)

    def __init__(self, app, exercise, child=False, parent=None, conversation=False):
        super().__init__(parent)
        self.app, self.exercise, self.child = app, exercise, child
        self.conversation = conversation
        self.limit_seconds = 12 if conversation or exercise.get('kind') == 'phrase' else 6
        self.actor = dict(app.actor)
        self.stream = None
        self.worker = None
        self.frames = []
        self.cancelled = False
        self.result = None
        self.saved = False
        self.request_id = None
        self.overflow = False
        self.level_value = 0
        layout = QVBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0); layout.setSpacing(8)
        self.status = QLabel('Батырманы басып, сөзді айт.' if child else 'Микрофонды басыңыз, сөзді айтыңыз, содан кейін тоқтатыңыз.')
        self.status.setWordWrap(True); self.status.setTextFormat(Qt.PlainText); self.status.setAlignment(Qt.AlignCenter)
        self.status.setAccessibleDescription('Дауыс жазбасының күйі')
        self.status.setObjectName('stateNotice')
        layout.addWidget(self.status)
        self.level = QProgressBar(); self.level.setRange(0, 100); self.level.setTextVisible(False)
        self.level.setAccessibleName('Микрофон дыбыс деңгейі'); self.level.setFixedHeight(12); self.level.hide()
        layout.addWidget(self.level)
        self.action = QPushButton('Сөзді айтамын' if child else 'Микрофонды қосу')
        self.action.setObjectName('kidPrimary' if child else 'primary')
        from design_system import StepDots
        self.processing=QProgressBar();self.processing.setRange(0,0);self.processing.setFixedHeight(8);self.processing.hide();layout.addWidget(self.processing)
        self.action.setMinimumHeight(58); self.action.setMinimumWidth(340)
        from child_ui import action_icon
        self.action.setIcon(action_icon('mic', True)); self.action.setIconSize(QSize(28, 28))
        self.action.setAccessibleName(self.action.text()); self.action.clicked.connect(self.toggle)
        layout.addWidget(self.action, 0, Qt.AlignHCenter)
        self.microphone = QComboBox()
        self.microphone.setAccessibleName('Жазуға арналған микрофон')
        self.microphone.addItem('Микрофон: автоматты таңдау', None)
        try:
            import sounddevice as sd
            for index, device in enumerate(sd.query_devices()):
                if device['max_input_channels'] > 0:
                    self.microphone.addItem(device['name'], index)
            selected = self.microphone.findData(getattr(app, '_microphone_device', None))
            self.microphone.setCurrentIndex(max(0, selected))
        except Exception:
            pass
        self.microphone.currentIndexChanged.connect(lambda: setattr(app, '_microphone_device', self.microphone.currentData()))
        layout.addWidget(self.microphone)
        self.retry = QPushButton('Нәтижені қайта сақтау'); self.retry.hide(); self.retry.clicked.connect(self.persist)
        layout.addWidget(self.retry)
        self.cancel_button = QPushButton('Бас тарту'); self.cancel_button.hide()
        self.cancel_button.clicked.connect(self.cancel_job); layout.addWidget(self.cancel_button)
        self.timer = QTimer(self); self.timer.setInterval(80); self.timer.timeout.connect(self.tick)
        if not model_ready():
            self.status.setText('Дауыс моделін орнату қажет. Ересектен көмек сұраңыз.')
            self.action.setEnabled(False)
        if not child:
            from ui_help import help_hint
            note = help_hint('Дауыс осы компьютерде өңделеді. Жазба өңдеуден кейін жойылады.\n' +
                          ('Танылған сұрақты тексеріп, «Жіберу» батырмасын өзіңіз басасыз.' if conversation else
                           'Жұлдыздар танылған сөздің сәйкестігін көрсетеді; бұл дыбыстардың айтылуын бағалау емес.'),'Дауыс туралы')
            layout.addWidget(note)

    def toggle(self):
        if self.stream is not None:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self):
        try:
            self.app.db.current(self.actor)
        except (ValueError, DatabaseError):
            self.status.setText('Сеанс аяқталды. Қайта кіріңіз.'); return
        if getattr(self.app, '_recording_panel', None) not in (None, self):
            self.status.setText('Алдымен алдыңғы жазуды тоқтатыңыз.'); return
        active = getattr(self.app, '_speech_job', None)
        if active and active.isRunning():
            self.status.setText('Алдыңғы жазба өңделіп жатыр. Сәл күтіңіз.'); return
        try:
            import numpy as np
            import sounddevice as sd
            self.app.stop_audio()
            self.frames = []; self.result = None; self.saved = False; self.overflow = False; self.cancelled = False
            self.captured_samples = 0
            self.retry.hide()
            selected_device = self.microphone.currentData()
            device = sd.query_devices(selected_device, kind='input')
            self.rate = int(device['default_samplerate'])
            def callback(data, count, timing, status):
                if self.captured_samples + count > self.rate * self.limit_seconds:
                    raise sd.CallbackStop
                self.captured_samples += count
                self.overflow = self.overflow or bool(status)
                self.frames.append(data.copy())
                self.level_value = min(100, int(float(np.sqrt(np.mean(data ** 2))) * 550))
            self.stream = sd.InputStream(device=selected_device, samplerate=self.rate, channels=1, dtype='float32', callback=callback)
            self.stream.start(); self.started = time.monotonic(); self.timer.start()
            self.microphone.setEnabled(False)
            self.app._recording = True; self.app._recording_panel = self; self.recording_changed.emit(True)
            self.cancel_button.show()
            self.action.setText('Тоқтату'); self.action.setAccessibleName('Жазбаны тоқтату')
            self.status.setText('Тыңдап тұрмын… Сөзді айт.'); self.level.show()
        except Exception:
            self.cancel_recording()
            self.status.setText('Микрофон ашылмады. Құрылғыны және Windows микрофон рұқсатын тексеріңіз.')

    def tick(self):
        self.level.setValue(self.level_value)
        elapsed = time.monotonic() - self.started
        self.status.setText('Тыңдап тұрмын… %s / %s сек' % (int(elapsed), self.limit_seconds))
        if elapsed >= self.limit_seconds:
            self.stop_recording()

    def cancel_recording(self):
        self.microphone.setEnabled(True)
        self.processing.hide()
        self.timer.stop()
        if self.stream:
            stream, self.stream = self.stream, None
            try:
                try:
                    stream.stop()
                finally:
                    stream.close()
            except Exception:
                pass
        self.frames = []; self.level.hide()
        if getattr(self.app, '_recording_panel', None) is self:
            self.app._recording = False; self.app._recording_panel = None
        self.recording_changed.emit(False)

    def cancel_job(self):
        self.cancelled = True
        self.cancel_recording()
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
        self.cancel_button.hide(); self.action.setEnabled(True); self.action.setText('Қайта жазу')
        self.status.setText('Жазба тоқтатылды. Қайта бастауға болады.')

    def stop_recording(self):
        import numpy as np
        self.microphone.setEnabled(True)
        self.timer.stop()
        if not self.stream:
            return
        stream, self.stream = self.stream, None
        try:
            try:
                stream.stop()
            finally:
                stream.close()
        except Exception:
            self.frames = []; self.level.hide()
            if getattr(self.app, '_recording_panel', None) is self:
                self.app._recording = False; self.app._recording_panel = None
            self.recording_changed.emit(False)
            self.failure('Микрофонмен байланыс үзілді. Қайта қосып көріңіз.'); return
        self.level.hide()
        if getattr(self.app, '_recording_panel', None) is self:
            self.app._recording = False; self.app._recording_panel = None
        self.recording_changed.emit(False)
        if self.overflow or not self.frames:
            self.frames = []; self.failure('Жазба үзіліп қалды. Қайта айтып көріңіз.'); return
        samples = np.concatenate(self.frames).reshape(-1)
        self.frames = []
        handle = tempfile.NamedTemporaryFile(prefix='sproutspeak_', suffix='.wav', delete=False)
        path = handle.name; handle.close()
        try:
            with wave.open(path, 'wb') as file:
                file.setnchannels(1); file.setsampwidth(2); file.setframerate(self.rate)
                file.writeframes((np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes())
            self.request_id = str(uuid4())
            self.worker = Recognition(path, None if self.conversation else self.exercise['word'], self.app)
            self.app._speech_job = self.worker
            self.worker.ready.connect(self.received); self.worker.failed.connect(self.failure)
            self.worker.finished.connect(self.worker.deleteLater)
            worker = self.worker
            def finished():
                if getattr(self.app, '_speech_job', None) is worker:
                    self.app._speech_job = None
                if self.worker is worker:
                    self.worker = None
            self.worker.finished.connect(finished)
            QApplication.instance().aboutToQuit.connect(worker.wait)
            self.action.setEnabled(False); self.action.setText('Өңделуде…')
            self.status.setText('Сөзіңді тексеріп жатырмын…'); self.processing.setVisible(not self.actor.get('reduced_motion',False)); self.worker.start()
        except Exception:
            Path(path).unlink(missing_ok=True)
            self.failure('Жазбаны өңдеу басталмады. Қайта көріңіз.')

    @Slot(str)
    def failure(self, message):
        self.processing.hide()
        if self.cancelled:
            return
        self.status.setText(message); self.action.setText('Қайта айтып көру')
        self.action.setAccessibleName(self.action.text()); self.action.setEnabled(True)
        self.cancel_button.hide()

    @Slot(dict)
    def received(self, result):
        self.processing.hide()
        if self.cancelled:
            return
        self.result = result
        self.persist()

    def persist(self):
        if self.saved or not self.result or self.cancelled:
            return
        if self.conversation:
            self.saved = True
            self.status.setText(self.result.get('transcript') or 'Сөзді тани алмадым. Қайта айтып көріңіз.')
            self.action.setEnabled(True); self.action.setText('Қайта жазу'); self.cancel_button.hide()
            self.evaluated.emit(self.result)
            return
        try:
            if self.app.db.permissions(self.actor, 'save_results'):
                self.app.db.save_speech(self.actor, self.exercise['id'], self.result, self.request_id)
            self.saved = True; self.retry.hide()
        except (ValueError, DatabaseError):
            self.status.setText('Нәтиже дайын, бірақ сақталмады. Қосылымды тексеріп, қайта сақтаңыз.')
            self.action.setEnabled(False); self.retry.show(); return
        result = self.result
        if result['status'] == 'scored':
            self.status.setText('Мен «%s» деп түсіндім · сәйкестік %s/5' % (result['transcript'], result['stars']))
        else:
            self.status.setText({'silent': 'Дауыс тым әлсіз. Төменнен микрофонды таңдап, жақынырақ айтып көр.',
                                 'clipped': 'Дыбыс тым қатты. Микрофоннан сәл алыста.',
                                 'uncertain': 'Сөзді анық тани алмадым. Бірге тағы айтайық.'}[result['status']])
        self.action.setText('Тағы айтамын' if self.child else 'Қайта жазу')
        self.action.setAccessibleName(self.action.text()); self.action.setEnabled(True)
        QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(self.status, self.status.text()))
        self.evaluated.emit(result)
        self.cancel_button.hide()

    def hideEvent(self, event):
        self.cancel_job()
        super().hideEvent(event)
