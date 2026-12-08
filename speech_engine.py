"""Local word-recognition feedback, deliberately NOT a phoneme/clinical score."""
import math
import re
import threading
import unicodedata
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parent / 'models' / 'whisper-turbo'
MODEL_REPO = 'dropbox-dash/faster-whisper-large-v3-turbo'
ENGINE = 'faster-whisper-large-v3-turbo/kk; word-match-v2'
_model = None
_lock = threading.Lock()


def normalized(text):
    # Keep Kazakh letters distinct: ә/а, қ/к, ң/н, ұ/ү/у must not collapse.
    return ' '.join(re.findall(r'[^\W\d_]+', unicodedata.normalize('NFC', text).casefold(), re.UNICODE))


def edit_distance(a, b):
    row = list(range(len(b) + 1))
    for i, char in enumerate(a, 1):
        following = [i]
        for j, other in enumerate(b, 1):
            following.append(min(following[-1] + 1, row[j] + 1, row[j-1] + (char != other)))
        row = following
    return row[-1]


def score_transcript(expected, transcript):
    target, heard = normalized(expected), normalized(transcript)
    if not target or not heard:
        raise ValueError('Бағалау үшін танылған сөз қажет.')
    # Score the whole utterance, not a cherry-picked matching word inside a sentence.
    similarity = max(0.0, 1 - edit_distance(target, heard) / max(len(target), len(heard)))
    stars = 5 if target == heard else 4 if similarity >= .75 else 3 if similarity >= .5 else 2 if similarity >= .25 else 1
    return {'stars': stars, 'similarity': similarity}


def model_ready():
    return all((MODEL_PATH / file).is_file() for file in ('model.bin', 'config.json', 'tokenizer.json', 'vocabulary.json'))


def prepare_audio(audio):
    import numpy as np
    # Measure short windows: silence before/after a word must not hide that word.
    audio = audio - np.mean(audio)
    size = 320
    usable = len(audio) // size * size
    windows = np.sqrt(np.mean(audio[:usable].reshape(-1, size) ** 2, axis=1)) if usable else np.array([0.0])
    peak_rms = float(np.max(windows))
    floor = float(np.percentile(windows, 20))
    active = int(np.sum(windows > max(.001, floor * 2.5))) * .02
    if peak_rms < .002 or active < .08:
        return audio, False
    gain = min(12.0, .10 / max(peak_rms, .001), .95 / max(float(np.max(np.abs(audio))), .001))
    return (audio * max(1.0, gain)).astype(np.float32), True


def reliable_segments(segments):
    if not segments:
        return False
    text = ' '.join(s.text.strip() for s in segments)
    return (bool(normalized(text)) and not re.search(r'(.)\1{5,}', text, re.UNICODE)
            and sum(s.avg_logprob for s in segments) / len(segments) >= -1.0
            and not all(s.no_speech_prob > .6 for s in segments)
            and not any(s.compression_ratio > 2.4 for s in segments))


def analyze_file(path, expected):
    import numpy as np
    import av
    from faster_whisper import WhisperModel
    chunks = []
    with av.open(str(path)) as source:
        resampler = av.AudioResampler(format='s16', layout='mono', rate=16000)
        samples = 0
        for frame in source.decode(audio=0):
            frame.pts = None
            for converted in resampler.resample(frame):
                chunk = converted.to_ndarray().reshape(-1)
                samples += len(chunk)
                if samples > 16000 * 12:
                    raise ValueError('Ұзақтығы 12 секундқа дейінгі жазба қажет.')
                chunks.append(chunk)
        for converted in resampler.resample(None):
            chunks.append(converted.to_ndarray().reshape(-1))
    audio = np.concatenate(chunks).astype(np.float32) / 32768 if chunks else np.zeros(0, dtype=np.float32)
    duration = len(audio) / 16000
    answer = dict(status='uncertain', transcript='', stars=None, similarity=None,
                  duration=round(duration, 3), engine=ENGINE)
    if not 0 < duration <= 12 or not np.isfinite(audio).all():
        raise ValueError('Ұзақтығы 12 секундқа дейінгі жазба қажет.')
    if duration < .4:
        answer['status'] = 'silent'
        return answer
    if float(np.mean(np.abs(audio) >= .99)) > .03:
        answer['status'] = 'clipped'
        return answer
    audio, has_signal = prepare_audio(audio)
    if not has_signal:
        answer['status'] = 'silent'
        return answer
    if not model_ready():
        raise ValueError('Дауыс моделі орнатылмаған. speech-setup.cmd файлын іске қосыңыз.')
    global _model
    with _lock:
        if _model is None:
            _model = WhisperModel(str(MODEL_PATH), device='cpu', compute_type='int8',
                                  cpu_threads=4, num_workers=1, local_files_only=True)
        options = dict(language='kk', beam_size=5,
            condition_on_previous_text=False, temperature=0,
            vad_filter=True, vad_parameters={'min_silence_duration_ms': 350, 'speech_pad_ms': 200},
            no_speech_threshold=.6, log_prob_threshold=-1.0, hallucination_silence_threshold=1.0,
            repetition_penalty=1.15, no_repeat_ngram_size=3,
            max_new_tokens=48 if expected is not None and len(normalized(expected).split()) <= 2 else 160)
        segments, _ = _model.transcribe(audio, **options)
        segments = list(segments)
        # VAD can trim a very short word; retry that audio without giving away the answer.
        if not reliable_segments(segments) and expected is not None and duration <= 6:
            options['vad_filter'] = False
            retry, _ = _model.transcribe(audio, **options)
            retry = list(retry)
            if reliable_segments(retry):
                segments = retry
    answer['transcript'] = ' '.join(s.text.strip() for s in segments).strip()[:1000]
    if not segments or not normalized(answer['transcript']):
        return answer
    if not reliable_segments(segments):
        return answer
    if expected is None:
        answer['status'] = 'transcribed'
        return answer
    answer.update(score_transcript(expected, answer['transcript']))
    answer['status'] = 'scored'
    return answer
