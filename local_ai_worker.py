import json
import sys
from cloud_services import tutor_answer

if __name__=='__main__':
    try:
        payload=json.loads(sys.stdin.buffer.read(50000).decode('utf-8'))
        result={'answer':tutor_answer(payload['question'],payload.get('context',{}),payload.get('history',[]))}
    except ValueError as error:result={'error':str(error)}
    except Exception:result={'error':'Жергілікті AI жауап бермеді. Қайта көріңіз.'}
    sys.stdout.buffer.write(json.dumps(result,ensure_ascii=False).encode('utf-8'))
