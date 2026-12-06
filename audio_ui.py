import hashlib
import shutil
import tempfile
import wave
from pathlib import Path

from PySide6.QtCore import QThread, QUrl, Qt, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QFileDialog, QApplication

from cloud_services import synthesize, configuration
from sample_voice import cached_sample, fetch_sample, online_speech


def sample_path(text):
    digest = hashlib.sha256(text.strip().casefold().encode()).hexdigest()
    return Path(__file__).with_name('assets') / 'audio' / (digest + '.wav')


class AudioJob(QThread):
    ready = Signal(bytes)
    failed = Signal(str)

    def __init__(self, text, parent):
        super().__init__(parent)
        self.text = text

    def run(self):
        try:
            audio = synthesize(self.text)
            if not self.isInterruptionRequested():
                self.ready.emit(audio)
        except ValueError as error:
            if not self.isInterruptionRequested():
                self.failed.emit(str(error))
        except Exception:
            if not self.isInterruptionRequested():
                self.failed.emit('Дыбыс дайындалмады. Қайта көріңіз.')


class PublicSampleJob(QThread):
    ready = Signal(object)
    failed = Signal(str)

    def __init__(self, text, parent):
        super().__init__(parent); self.text = text
        QApplication.instance().aboutToQuit.connect(self.requestInterruption)
        QApplication.instance().aboutToQuit.connect(self.wait)

    def run(self):
        try:
            path = fetch_sample(self.text, self.isInterruptionRequested)
            if not self.isInterruptionRequested(): self.ready.emit(path)
        except Exception:
            if not self.isInterruptionRequested():
                self.failed.emit('Дауыс жүктелмеді. Интернетті тексеріп, қайта тыңдап көріңіз.')


class ReplyVoiceJob(QThread):
    ready=Signal(bytes)
    failed=Signal(str)
    def __init__(self,text,parent):
        super().__init__(parent);self.text=text
        QApplication.instance().aboutToQuit.connect(self.requestInterruption)
        QApplication.instance().aboutToQuit.connect(self.wait)
    def run(self):
        try:
            audio=online_speech(self.text,self.isInterruptionRequested)
            if not self.isInterruptionRequested():self.ready.emit(audio)
        except Exception:
            if not self.isInterruptionRequested():
                self.failed.emit('Жауап дыбысталмады. Интернетті тексеріңіз немесе мәтінді оқыңыз.')


class ListenPanel(QWidget):
    def __init__(self, app, text, child=False, cloud_allowed=True, parent=None, require_consent=False, public_sample=False, online_reply=False):
        super().__init__(parent)
        self.app, self.text, self.child = app, text, child
        self.cloud_allowed = cloud_allowed
        self.require_consent = bool(require_consent or online_reply)
        self.public_sample = bool(public_sample and not self.require_consent)
        self.online_reply = online_reply
        self.generation = 0
        self.job = None
        self.temporary = None
        self.cancelled = False
        self.player = QMediaPlayer(self)
        self.output = QAudioOutput(self)
        from PySide6.QtCore import QSettings
        self.output.setVolume(int(QSettings('SproutSpeak','Desktop').value('volume',80))/100)
        self.player.setAudioOutput(self.output)
        self.player.errorOccurred.connect(lambda *args: self.show_error('Аудио ашылмады. Басқа үлгіні таңдаңыз.'))
        self.player.playbackStateChanged.connect(self.playback_changed)
        body = QVBoxLayout(self); body.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.listen = QPushButton('Тыңдайық' if child else 'Үлгіні тыңдау')
        self.listen.setMinimumHeight(48); self.listen.clicked.connect(self.start)
        self.slow = QPushButton('Баяу'); self.slow.setCheckable(True)
        self.slow.toggled.connect(lambda enabled: self.player.setPlaybackRate(.8 if enabled else 1.0))
        self.stop_button = QPushButton('Тоқтату'); self.stop_button.clicked.connect(self.stop)
        for item in (self.listen, self.slow, self.stop_button):
            item.setAccessibleName(item.text()); row.addWidget(item)
        body.addLayout(row)
        if child:
            self.slow.hide();self.stop_button.hide()
            self.listen.setObjectName('kidListen')
            from child_ui import action_icon
            from PySide6.QtCore import QSize
            self.listen.setIcon(action_icon('speaker'));self.listen.setIconSize(QSize(30,30))
        self.status = QLabel(''); self.status.setWordWrap(True); self.status.setTextFormat(Qt.PlainText)
        self.status.setObjectName('muted'); body.addWidget(self.status); self.status.hide()
        if not child and app.actor.get('role') in ('admin', 'superadmin'):
            add = QPushButton('Үлгі аудионы қосу (.wav)'); add.clicked.connect(self.import_sample)
            body.addWidget(add)

    def set_status(self, message):
        self.status.setText(message); self.status.setVisible(bool(message))

    def playback_changed(self, state):
        if self.child:
            active=state!=QMediaPlayer.PlaybackState.StoppedState
            self.slow.setVisible(active);self.stop_button.setVisible(active)
        if state == QMediaPlayer.PlaybackState.StoppedState:
            self.listen.setEnabled(True)

    def show_error(self, message):
        if not self.cancelled:
            self.set_status(message); self.listen.setEnabled(True)

    def start(self):
        if self.job and self.job.isRunning():
            return
        self.cancelled = False
        try:
            actor = self.app.db.current(self.app.actor)
            if self.require_consent and (actor.get('mode') == 'child' or not actor.get('cloud_ai_consent')):
                self.show_error('Жауапты тыңдау үшін дыбыстау келісімін қосыңыз.'); return
        except Exception:
            self.show_error('Сеанс аяқталды. Қайта кіріңіз.'); return
        if getattr(self.app, '_recording', False):
            self.show_error('Алдымен дауыс жазуын тоқтатыңыз.'); return
        if not self.text.strip():
            self.show_error('Алдымен тыңдайтын мәтінді таңдаңыз.'); return
        self.app.stop_audio(except_panel=self)
        path = sample_path(self.text)
        if path.is_file():
            self.set_status('')
            self.play(path); return
        if self.public_sample:
            cached = cached_sample(self.text)
            if cached.is_file() and cached.stat().st_size:
                self.set_status(''); self.play(cached); return
        # Child prompts send only the published target, never a child's voice or identity.
        if not self.cloud_allowed:
            self.show_error('Бұл мәтін үшін бұлттық дыбыстау өшірулі. Жергілікті аудио үлгісін қосуға болады.'); return
        if self.public_sample:
            self.listen.setEnabled(False); self.set_status('Қазақша үлгі жүктелуде…')
            self.generation += 1; token = self.generation
            self.job = PublicSampleJob(self.text, self.app)
            def ready(path):
                if token != self.generation or self.cancelled: return
                self.set_status(''); self.play(path)
            self.job.ready.connect(ready)
            self.job.failed.connect(lambda message: self.show_error(message) if token == self.generation else None)
            job = self.job
            job.finished.connect(lambda: setattr(self, 'job', None) if self.job is job else None)
            job.finished.connect(job.deleteLater); job.start(); return
        try:
            settings = configuration()
            if not settings.get('has_azure_key') or not settings.get('region'):
                if self.online_reply:
                    self.listen.setEnabled(False);self.set_status('Жауап дыбысталуда…')
                    self.generation+=1;token=self.generation
                    self.job=ReplyVoiceJob(self.text,self.app);job=self.job
                    job.ready.connect(lambda audio:self.received(audio,'.mp3') if token==self.generation else None)
                    job.failed.connect(lambda error:self.show_error(error) if token==self.generation else None)
                    job.finished.connect(lambda:setattr(self,'job',None) if self.job is job else None)
                    job.finished.connect(job.deleteLater);job.start();return
                self.show_error('Жергілікті аудио жоқ. Қазақша дауыс қызметін әкімші «AI және дауыс» бөлімінде баптайды.'); return
        except ValueError as error:
            self.show_error(str(error)); return
        self.listen.setEnabled(False); self.set_status('Дыбыс дайындалуда…')
        self.generation += 1
        token = self.generation
        self.job = AudioJob(self.text, self.app)
        self.job.ready.connect(lambda audio: self.received(audio) if token == self.generation else None)
        self.job.failed.connect(lambda error: self.show_error(error) if token == self.generation else None)
        self.job.finished.connect(self.job.deleteLater)
        job = self.job
        self.job.finished.connect(lambda: setattr(self, 'job', None) if self.job is job else None)
        self.job.start()

    def received(self, audio, suffix='.wav'):
        if self.cancelled:
            return
        if self.require_consent:
            try:
                actor = self.app.db.current(self.app.actor)
                if actor.get('mode') == 'child' or not actor.get('cloud_ai_consent'):
                    self.stop(); return
            except Exception:
                self.stop(); return
        try:
            self.clean_temporary()
            with tempfile.NamedTemporaryFile(prefix='sproutspeak_tts_', suffix=suffix, delete=False) as file:
                file.write(audio); self.temporary = Path(file.name)
            self.set_status('')
            self.play(self.temporary)
        except OSError:
            self.show_error('Аудионы уақытша сақтау мүмкін болмады.')

    def play(self, path):
        if self.cancelled or getattr(self.app, '_recording', False):
            return
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.player.setPlaybackRate(.8 if self.slow.isChecked() else 1.0)
        self.player.play(); self.listen.setEnabled(True)

    def clean_temporary(self):
        self.player.stop(); self.player.setSource(QUrl())
        if self.temporary:
            try:
                self.temporary.unlink(missing_ok=True)
            except OSError:
                pass
            self.temporary = None

    def stop(self):
        self.cancelled = True
        self.generation += 1
        self.clean_temporary()
        if self.job and self.job.isRunning():
            self.job.requestInterruption()
        self.listen.setEnabled(True)

    def set_text(self, text):
        self.stop()
        self.text = str(text)
        self.set_status('')

    def hideEvent(self, event):
        self.stop(); self.clean_temporary()
        super().hideEvent(event)

    def import_sample(self):
        actor = self.app.db.current(self.app.actor)
        if actor['role'] not in ('admin', 'superadmin'):
            self.show_error('Аудио қосуға рұқсат жоқ.'); return
        name, _ = QFileDialog.getOpenFileName(self, 'Қазақша дыбыс үлгісін таңдау', '', 'WAV (*.wav)')
        if not name:
            return
        try:
            path = Path(name)
            if path.stat().st_size > 12000000:
                raise ValueError()
            with wave.open(str(path)) as audio:
                if not 0 < audio.getnframes() / audio.getframerate() <= 60:
                    raise ValueError()
            target = sample_path(self.text); target.parent.mkdir(parents=True, exist_ok=True)
            if path.resolve() != target.resolve():
                shutil.copyfile(path, target)
            self.set_status('Үлгі сақталды. Енді интернетсіз тыңдауға болады.')
        except (OSError, ValueError, wave.Error, EOFError):
            self.show_error('Ұзақтығы 60 секундқа дейінгі жарамды WAV файлын таңдаңыз.')
