"""The query cache: stored query vectors (eval/query_meta.jsonl + eval/query_vectors.f16.npy), looked up by cache_key."""
from __future__ import annotations

import json

import numpy as np

from app.embed.base import cache_key, normalize_rows
from app.settings import Settings


class QueryCache:
    def __init__(self, settings: Settings):
        folder = settings.data_root / "eval"
        meta_path, vec_path = folder / "query_meta.jsonl", folder / "query_vectors.f16.npy"
        self._rows: dict[str, int] = {}
        self._vectors = np.zeros((0, int(settings.dims)), dtype=np.float32)
        if not (meta_path.exists() and vec_path.exists()):
            return
        self._vectors = normalize_rows(np.load(vec_path).astype(np.float32))
        with meta_path.open(encoding="utf-8") as fh:
            metas = [json.loads(line) for line in fh if line.strip()]
        if len(metas) != self._vectors.shape[0]:
            raise ValueError(f"query cache: {len(metas)} meta rows but {self._vectors.shape[0]} vectors")
        for position, meta in enumerate(metas):
            self._rows[meta["key"]] = position

    def __len__(self) -> int:
        return len(self._rows)

    def get(self, text: str, instruction: str | None) -> np.ndarray | None:
        position = self._rows.get(cache_key(text, instruction))
        return None if position is None else self._vectors[position].copy()
