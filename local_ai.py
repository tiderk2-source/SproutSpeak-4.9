"""Loopback-only Ollama conversations; no credentials or cloud fallback."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import URLError, HTTPError

BASE = 'http://127.0.0.1:11434'

def readiness(model):
    """Read-only check: never starts a server or downloads a model."""
    try:
        response=request('/api/tags',timeout=3)
        names={item.get('name','') for item in response.get('models',[])}
    except (OSError,URLError,ValueError,AttributeError,TypeError):
        return 'AI серверіне қосылу мүмкін болмады. Ollama іске қосылғанын тексеріңіз.'
    expected=model if ':' in model else model+':latest'
    if model in names or expected in names:
        return 'Жергілікті AI дайын. Модель: '+model
    return 'Ollama ашық, бірақ таңдалған модель орнатылмаған: '+model

def run_cancellable(question,context,history,cancelled):
    worker=None
    try:
        worker=subprocess.Popen([sys.executable,'-X','utf8','-B',str(Path(__file__).with_name('local_ai_worker.py'))],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        payload=json.dumps({'question':question,'context':context,'history':history}).encode('utf-8')
        deadline=time.monotonic()+180
        while True:
            if cancelled():return ''
            if time.monotonic()>deadline:raise ValueError('AI жауабы кешікті. Қысқа сұрақпен қайта көріңіз.')
            try:
                output,_=worker.communicate(payload,timeout=.15);break
            except subprocess.TimeoutExpired:payload=None
        if worker.returncode or len(output)>30000:raise ValueError('Жергілікті AI сұхбаты аяқталмады.')
        result=json.loads(output.decode('utf-8'))
        if result.get('error'):raise ValueError(result['error'])
        return result.get('answer','')
    finally:
        if worker and worker.poll() is None:
            worker.terminate()
            try:worker.wait(timeout=2)
            except subprocess.TimeoutExpired:worker.kill();worker.wait()

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def request(path, payload=None, timeout=3):
    data=None if payload is None else json.dumps(payload,ensure_ascii=False).encode('utf-8')
    req=Request(BASE+path,data=data,headers={'Content-Type':'application/json'})
    with build_opener(ProxyHandler({}),NoRedirect).open(req,timeout=timeout) as response:
        raw=response.read(200001)
    if len(raw)>200000:raise ValueError('AI жауабы тым ұзын.')
    return json.loads(raw)

def ensure_server():
    try:
        request('/api/version');return
    except (OSError,URLError,ValueError):
        pass
    exe=Path(os.environ.get('LOCALAPPDATA',''))/'SproutSpeak'/'ollama'/'ollama.exe'
    installed=str(exe) if exe.is_file() else shutil.which('ollama')
    if not installed:raise ValueError('Жергілікті AI орнатылмаған. Ollama орнатыңыз.')
    env=dict(os.environ,OLLAMA_HOST='127.0.0.1:11434',OLLAMA_NO_CLOUD='1',OLLAMA_CONTEXT_LENGTH='4096')
    subprocess.Popen([installed,'serve'],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    for _ in range(30):
        time.sleep(.3)
        try:
            request('/api/version');return
        except (OSError,URLError,ValueError):pass
    raise ValueError('Жергілікті AI ашылмады. Ollama жұмысын тексеріңіз.')

def chat(model,instructions,messages):
    ensure_server()
    payload={'model':model,'messages':[{'role':'system','content':instructions}]+messages,
             'stream':False,'think':False,'keep_alive':'10m',
             'options':{'num_ctx':4096,'num_predict':300,'temperature':.3,'repeat_penalty':1.08}}
    try:
        result=request('/api/chat',payload,timeout=150)
    except HTTPError as error:
        if error.code==404:raise ValueError('Жергілікті модель табылмады. Модельді жүктеп алыңыз.') from None
        raise ValueError('Жергілікті AI жауап бермеді. Қайта көріңіз.') from None
    except (OSError,URLError,ValueError):
        raise ValueError('Жергілікті AI жауабы кешікті. Сұрақты қысқартып қайталаңыз.') from None
    answer=str(result.get('message',{}).get('content','')).strip()
    if not answer:raise ValueError('AI бос жауап берді. Сұрақты қайталаңыз.')
    return answer[:4000]
