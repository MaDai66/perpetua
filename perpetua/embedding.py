"""Dependency-free hashed embedding + similarity.

This is the *retrieval primitive* perpetua inherits from aleph-memory
(github.com/cognis-digital/aleph-memory): a signed hashed bag-of-words vector
that costs O(tokens) to build and O(dim) to compare. Retrieval over N memories
is therefore an O(N * dim) scan with a tiny constant — no ANN index to train,
no external service, runs anywhere with the standard library.

The point is not that this is a *strong* semantic encoder (it is deliberately
weak — a stand-in for a learned encoder or a photonic/quantum feature map). The
point is that the whole memory hierarchy above it is agnostic to the encoder:
swap `embed` for a real sentence-transformer and every honest result about
*cost* and *bounded growth* still holds, because those come from the hierarchy,
not the encoder.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any

_TOKEN = re.compile(r"[a-z0-9]+")


def content_address(data: Any) -> str:
    """Stable BLAKE2b content address. Equal payloads -> one address."""
    blob = json.dumps(data, sort_keys=True, default=str, ensure_ascii=False).encode("utf-8")
    return hashlib.blake2b(blob, digest_size=16).hexdigest()


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def embed(text: str, dim: int = 128) -> list[float]:
    """Signed hashed bag-of-words embedding (unit-normalised).

    Inherited from aleph-memory. Signed hashing (one +1 bucket, one -1 bucket
    per token) halves collision bias. Pure stdlib, deterministic.
    """
    vec = [0.0] * dim
    for tok in _TOKEN.findall(text.lower()):
        h = int(hashlib.blake2b(tok.encode(), digest_size=8).hexdigest(), 16)
        vec[h % dim] += 1.0
        vec[(h >> 8) % dim] -= 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))
