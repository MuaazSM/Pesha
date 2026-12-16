"""Embedder interface and helpers shared by every embedding source."""
from __future__ import annotations

import hashlib
import unicodedata
from typing import Protocol, Sequence

import numpy as np


class Embedder(Protocol):
    source: str

    def embed(self, texts: Sequence[str], instruction: str | None) -> np.ndarray:
        """Return float32 array of shape (len(texts), dims) with unit-length rows."""
        ...


def normalize_rows(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float32)
    if x.ndim == 1:
        x = x[None, :]
    norms = np.linalg.norm(x, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (x / norms).astype(np.float32)


def cache_key(text: str, instruction: str | None) -> str:
    collapsed = " ".join(text.split())
    canonical = unicodedata.normalize("NFC", collapsed).lower()
    return hashlib.sha1((canonical + "\n" + (instruction or "")).encode("utf-8")).hexdigest()
