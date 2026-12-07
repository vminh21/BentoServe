"""Deterministic fake embedder: bag-of-words hashed into a fixed-size vector."""

import hashlib

import numpy as np

DIM = 64


def fake_embed(texts):
    out = np.zeros((len(texts), DIM), dtype=np.float32)
    for i, text in enumerate(texts):
        for word in text.lower().split():
            h = int(hashlib.md5(word.strip(".,?!").encode()).hexdigest(), 16)
            out[i, h % DIM] += 1.0
    norms = np.linalg.norm(out, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return out / norms
