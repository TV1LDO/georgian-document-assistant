"""Local E5 embeddings: masked mean pooling and cosine similarity."""
from pathlib import Path
from threading import Lock

MODEL_DIR = Path(__file__).resolve().parents[1] / '.models' / 'multilingual-e5-small'
_encoder = None
_lock = Lock()


def available():
    return (MODEL_DIR / 'model_quantized.onnx').exists() and (MODEL_DIR / 'tokenizer.json').exists()


class Encoder:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.tokenizer = Tokenizer.from_file(str(MODEL_DIR / 'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=512)
        self.tokenizer.enable_padding(pad_id=1, pad_token='<pad>')
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(MODEL_DIR / 'model_quantized.onnx'), sess_options=options, providers=['CPUExecutionProvider'])
        self.lock = Lock()

    def encode(self, texts, prefix):
        import numpy as np
        results = []
        with self.lock:
            for offset in range(0, len(texts), 8):
                batch = self.tokenizer.encode_batch([prefix + text for text in texts[offset:offset + 8]])
                ids = np.asarray([item.ids for item in batch], dtype=np.int64)
                mask = np.asarray([item.attention_mask for item in batch], dtype=np.int64)
                feeds = {'input_ids': ids, 'attention_mask': mask, 'token_type_ids': np.zeros_like(ids)}
                output = self.session.run(None, {item.name: feeds[item.name] for item in self.session.get_inputs()})[0]
                pooled = (output * mask[..., None]).sum(axis=1) / np.maximum(mask.sum(axis=1)[:, None], 1)
                pooled /= np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
                results.extend(pooled)
        return np.asarray(results, dtype=np.float32)


def encoder():
    global _encoder
    with _lock:
        if _encoder is None:
            if not available():
                raise RuntimeError('Semantic model not installed')
            _encoder = Encoder()
    return _encoder


def search(question, chunks, vectors, threshold=0.80):
    query = encoder().encode([question], 'query: ')[0]
    scores = vectors @ query
    order = scores.argsort()[::-1][:3]
    return [{'page': chunks[int(i)]['page'], 'text': chunks[int(i)]['text'],
             'similarity': round(float(scores[i]), 4)} for i in order if scores[i] >= threshold]
