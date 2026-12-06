"""Disposable inference process: native inference can be cancelled safely."""
import json
import sys


if __name__ == '__main__':
    sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        from speech_engine import analyze_file
        value = json.loads(sys.stdin.read(16000))
        answer = analyze_file(value['path'], value.get('expected'))
        print(json.dumps({'result': answer}, ensure_ascii=False))
    except Exception:
        print(json.dumps({'error': 'Дауыс өңделмеді. Қайта айтып көріңіз.'}, ensure_ascii=False))
