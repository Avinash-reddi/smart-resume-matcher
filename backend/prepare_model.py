"""Install the pinned CPU MiniLM assets before starting the app."""

import shutil
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

MODEL_DIR = Path(__file__).resolve().parent / "models" / "minilm"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
SOURCE = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REVISION}/"
ASSETS = {
    "onnx/model_quint8_avx2.onnx": (
        "model.onnx",
        "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
    ),
    "tokenizer.json": (
        "tokenizer.json",
        "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    ),
}


def prepare():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for remote, (name, checksum) in ASSETS.items():
        path = MODEL_DIR / name
        if path.exists() and sha256(path.read_bytes()).hexdigest() == checksum:
            continue
        with NamedTemporaryFile(dir=MODEL_DIR, delete=False) as temp:
            pending = Path(temp.name)
        try:
            with urlopen(SOURCE + remote, timeout=60) as src, pending.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            if sha256(pending.read_bytes()).hexdigest() != checksum:
                raise ValueError(f"Checksum mismatch for {name}")
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)
    print("MiniLM assets are ready.")


if __name__ == "__main__":
    prepare()
