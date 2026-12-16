"""Shared test setup: point settings at the tiny fixture index; provide a stub embedder (no network, no key)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Sequence

import numpy as np
import pytest

from app.embed.base import normalize_rows
from app.settings import reset_settings

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture(autouse=True)
def fixture_data_root(monkeypatch):
    monkeypatch.setenv("NCO_DATA_ROOT", str(FIXTURES))
    for name in ("PARAM2_API_BASE", "PARAM2_API_KEY", "PARAM2_API_MODEL", "PARAM2_API_AUTH_HEADER",
                 "EMBED_BACKEND", "SERVICE_URL", "TRUST_PROXY"):
        monkeypatch.delenv(name, raising=False)
    reset_settings()
    yield FIXTURES
    reset_settings()


def _seed(text: str) -> int:
    return int.from_bytes(hashlib.sha1(text.encode("utf-8")).digest()[:8], "big")


class StubEmbedder:
    """`occ:<code>` -> that occupation's title vector plus noise 0.01; anything else -> a fixed random unit vector."""

    source = "stub"

    def __init__(self, root: Path = FIXTURES):
        vectors = np.load(root / "index" / "vectors.f16.npy").astype(np.float32)
        self.dims = vectors.shape[1]
        self.title_vectors: dict[str, np.ndarray] = {}
        with (root / "index" / "vector_meta.jsonl").open(encoding="utf-8") as fh:
            for line in fh:
                meta = json.loads(line)
                if meta["level"] == "occupation" and meta["view"] == "title":
                    self.title_vectors[meta["target"]] = vectors[meta["row"]]
        self.calls: list[tuple[list[str], str | None]] = []

    def embed(self, texts: Sequence[str], instruction: str | None) -> np.ndarray:
        self.calls.append((list(texts), instruction))
        out = np.empty((len(texts), self.dims), dtype=np.float32)
        for i, text in enumerate(texts):
            rng = np.random.default_rng(_seed(text))
            code = text[4:] if text.startswith("occ:") else None
            if code in self.title_vectors:
                out[i] = self.title_vectors[code] + 0.01 * rng.standard_normal(self.dims)
            else:
                out[i] = rng.standard_normal(self.dims)
        return normalize_rows(out)


@pytest.fixture
def stub_embedder() -> StubEmbedder:
    return StubEmbedder()
