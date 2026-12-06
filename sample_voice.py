"""Cached Kazakh speech for explicitly public exercise samples."""
import asyncio
import hashlib
import os
from pathlib import Path
import tempfile
from contextlib import aclosing

VOICE = 'kk-KZ-AigulNeural'


def online_speech(text, cancelled=lambda: False):
    """Return ephemeral reply audio; never add conversation text to the sample cache."""
    import edge_tts
    if not text.strip() or len(text)>4000:
        raise ValueError('Қысқа жауапты таңдаңыз (4000 таңбаға дейін).')
    async def download():
        chunks=bytearray()
        async with aclosing(edge_tts.Communicate(text.strip(),VOICE).stream()) as stream:
            async for chunk in stream:
                if cancelled():raise InterruptedError()
                if chunk['type']=='audio':chunks.extend(chunk['data'])
                if len(chunks)>8000000:raise ValueError('Аудио тым ұзақ.')
        if cancelled():raise InterruptedError()
        if not chunks:raise ValueError('Дауыс қызметі бос жауап берді.')
        return bytes(chunks)
    async def bounded():return await asyncio.wait_for(download(),timeout=45)
    return asyncio.run(bounded())


def cached_sample(text):
    digest = hashlib.sha256((VOICE + '\n' + text.strip()).encode('utf-8')).hexdigest()
    return Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'SproutSpeak' / 'sample-audio' / (digest + '.mp3')


def fetch_sample(text, cancelled=lambda: False):
    import edge_tts
    target = cached_sample(text)
    if target.is_file() and target.stat().st_size > 0:
        return target
    if not text.strip() or len(text) > 2000:
        raise ValueError('Тыңдайтын үлгі мәтіні дұрыс емес.')
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(suffix='.mp3', dir=target.parent)
    os.close(descriptor)
    temporary = Path(temporary)
    async def download():
        with temporary.open('wb') as output:
            async with aclosing(edge_tts.Communicate(text.strip(), VOICE).stream()) as stream:
                async for chunk in stream:
                    if cancelled():
                        raise InterruptedError()
                    if chunk['type'] == 'audio':
                        output.write(chunk['data'])
    async def bounded():
        await asyncio.wait_for(download(), timeout=25)
    try:
        asyncio.run(bounded())
        if cancelled():
            raise InterruptedError()
        if not temporary.stat().st_size:
            raise ValueError('Дауыс қызметі бос жауап берді.')
        temporary.replace(target)
        return target
    finally:
        temporary.unlink(missing_ok=True)
