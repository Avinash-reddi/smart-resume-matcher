import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "minilm"
MODEL_LOCK = Lock()


@lru_cache(maxsize=1)
def _load_model():
    if not (MODEL_DIR / "model.onnx").is_file() or not (MODEL_DIR / "tokenizer.json").is_file():
        return None
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(
        str(MODEL_DIR / "model.onnx"), options, providers=["CPUExecutionProvider"]
    )
    tokenizer = Tokenizer.from_file(str(MODEL_DIR / "tokenizer.json"))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    return tokenizer, session


def _chunks(tokenizer, text):
    ids = tokenizer.encode(text, add_special_tokens=False).ids
    chunks = [ids[start : start + 240] for start in range(0, len(ids), 240)] or [[]]
    if len(chunks) > 8:
        chunks = [chunks[i] for i in np.linspace(0, len(chunks) - 1, 8, dtype=int)]
    return [
        [tokenizer.token_to_id("[CLS]"), *chunk, tokenizer.token_to_id("[SEP]")] for chunk in chunks
    ]


def _unit(vector):
    return vector / max(float(np.linalg.norm(vector)), 1e-12)


def _word_similarity(left, right):
    stop = {
        "a",
        "an",
        "the",
        "in",
        "and",
        "or",
        "to",
        "with",
        "of",
        "at",
        "for",
        "we",
        "are",
        "you",
        "is",
        "as",
        "be",
        "our",
        "will",
        "on",
        "by",
    }

    def counts(text):
        return Counter(word for word in re.findall(r"[\w+#]+", text.lower()) if word not in stop)

    a, b = counts(left), counts(right)
    dot = sum(count * b[word] for word, count in a.items())
    norm = (sum(n * n for n in a.values()) * sum(n * n for n in b.values())) ** 0.5
    return dot / norm if norm else 0.0


def compare_documents(resume_text, job_description):
    # No network or model download is allowed on the scoring path.
    with MODEL_LOCK:
        model = _load_model()
    if model is None:
        return round(100 * _word_similarity(resume_text, job_description), 2), "Text Similarity"

    tokenizer, session = model
    resume = _chunks(tokenizer, resume_text)
    batches = resume + _chunks(tokenizer, job_description)
    vectors = []
    for start in range(0, len(batches), 4):
        group = batches[start : start + 4]
        width = max(map(len, group))
        ids = np.zeros((len(group), width), dtype=np.int64)
        mask = np.zeros_like(ids)
        for row, tokens in enumerate(group):
            ids[row, : len(tokens)] = tokens
            mask[row, : len(tokens)] = 1
        hidden = session.run(
            None, {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        )[0]
        means = (hidden * mask[:, :, None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        vectors.extend(_unit(vector) for vector in means)
    similarity = np.dot(
        _unit(np.mean(vectors[: len(resume)], axis=0)),
        _unit(np.mean(vectors[len(resume) :], axis=0)),
    )
    return round(float(np.clip(similarity, 0, 1)) * 100, 2), "Semantic Similarity"
