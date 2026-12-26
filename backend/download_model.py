"""Explicit setup step. Downloads public model files, never user documents."""
from pathlib import Path
import shutil
import os
from semantic import MODEL_DIR
os.environ.setdefault('HF_HOME', str(MODEL_DIR.parent / 'hf'))
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
from huggingface_hub import hf_hub_download

if __name__ == '__main__':
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    cache = str(Path(__file__).resolve().parents[1] / '.models' / 'cache')
    for filename in ['tokenizer.json', 'onnx/model_quantized.onnx']:
        source = hf_hub_download('Xenova/multilingual-e5-small', filename, revision='761b726', cache_dir=cache)
        shutil.copyfile(source, MODEL_DIR / Path(filename).name)
    print('Local semantic model ready:', MODEL_DIR)
