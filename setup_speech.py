"""Download the public recognition model once; recordings never leave the device."""
import json
from pathlib import Path
from huggingface_hub import snapshot_download
from speech_engine import MODEL_PATH, MODEL_REPO


if __name__ == '__main__':
    repo = MODEL_REPO
    revision = '0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf'
    snapshot_download(repo, revision=revision, local_dir=str(MODEL_PATH),
        allow_patterns=['config.json', 'model.bin', 'tokenizer.json', 'vocabulary.*', 'preprocessor_config.json'])
    (MODEL_PATH / 'SOURCE.json').write_text(json.dumps({'repo': repo, 'revision': revision}), encoding='utf-8')
    print('Speech model ready:', MODEL_PATH)
