"""The loaded index and the run-time objects built from it (loaded once, at start-up)."""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from app.embed.cache import QueryCache
from app.embed.chain import EmbedChain
from app.ratelimit import RateLimiter
from app.search.lexical import BM25Family, occupation_docs
from app.settings import Settings, get_settings

NORM_TOLERANCE = 0.01


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_eshram(path: Path) -> dict[str, dict[str, str]]:
    """e-Shram job role and sector per occupation code (lowest S.No wins); a missing file gives an empty mapping."""
    if not path.exists():
        return {}
    mapping: dict[str, dict[str, str]] = {}
    for row in sorted(_read_jsonl(path), key=lambda r: int(r["sno"])):
        mapping.setdefault(row["code"], {"job_role": row["job_role"], "sector": row["sector"]})
    return mapping


class Index:
    """Records, vectors and the BM25 index. Read-only after construction."""

    def __init__(self, settings: Settings):
        root = settings.data_root
        self.occupations = _read_jsonl(root / "data" / "processed" / "occupations.jsonl")
        self.families = _read_jsonl(root / "data" / "processed" / "families.jsonl")
        self.eshram = load_eshram(root / "data" / "processed" / "eshram.jsonl")
        meta = _read_jsonl(root / "index" / "vector_meta.jsonl")
        self.V = np.load(root / "index" / "vectors.f16.npy").astype(np.float32)
        if self.V.shape[0] != len(meta):
            raise ValueError(f"index: {self.V.shape[0]} vectors but {len(meta)} meta rows")
        norms = np.linalg.norm(self.V, axis=1)
        if norms.size and np.any(np.abs(norms - 1.0) > NORM_TOLERANCE):
            raise ValueError("index: vectors are not unit length (1 +/- 0.01)")

        self.family_codes = [f["code"] for f in self.families]
        self.family_index = {code: i for i, code in enumerate(self.family_codes)}
        self.occ_index = {o["code"]: i for i, o in enumerate(self.occupations)}
        self.family_occs: list[list[int]] = [[] for _ in self.families]
        for i, occ in enumerate(self.occupations):
            self.family_occs[self.family_index[occ["family_code"]]].append(i)

        self.row_family = np.asarray([self.family_index[m["family"]] for m in meta], dtype=np.int64)
        self.row_occ = np.asarray(
            [self.occ_index[m["target"]] if m["level"] == "occupation" else -1 for m in meta], dtype=np.int64)
        self.in_eval = np.asarray([bool(m["in_eval"]) for m in meta], dtype=bool)

        # Stored text and view per row (row i is line i of texts.jsonl), for the evidence line (PRD §3 A5).
        texts = _read_jsonl(root / "index" / "texts.jsonl")
        if len(texts) != len(meta) or any(t["text_sha1"] != m["text_sha1"] for t, m in zip(texts, meta)):
            raise ValueError("index: texts.jsonl does not line up with vector_meta.jsonl")
        self.row_text: list[str] = [t["text"] for t in texts]
        self.row_view: list[str] = [m["view"] for m in meta]
        family_rows: list[list[int]] = [[] for _ in self.families]
        for row, fam in enumerate(self.row_family):
            family_rows[int(fam)].append(row)
        self.family_rows = [np.asarray(r, dtype=np.int64) for r in family_rows]

        self.bm25 = BM25Family(
            occupation_docs(self.occupations, root, settings.lexical_eshram),
            [self.family_index[o["family_code"]] for o in self.occupations],
            len(self.families), settings.bm25_k1, settings.bm25_b)

    @property
    def rows(self) -> int:
        return int(self.V.shape[0])


@dataclass
class Runtime:
    settings: Settings
    index: Index
    cache: QueryCache
    chain: Any
    service: Any
    limiter: RateLimiter


def build_runtime(settings: Settings, api: Any = None) -> Runtime:
    from app.search.service import SearchService  # service imports Index from this module's neighbours

    index = Index(settings)
    cache = QueryCache(settings)
    chain = EmbedChain(settings, api=api, cache=cache)
    return Runtime(settings, index, cache, chain, SearchService(settings, index, chain),
                   RateLimiter(settings.rate_per_minute, settings.rate_per_day))


_runtime: Runtime | None = None
_lock = threading.Lock()


def get_runtime() -> Runtime:
    """The shared runtime; rebuilt only if the settings object changed (tests reset settings)."""
    global _runtime
    settings = get_settings()
    with _lock:
        if _runtime is None or _runtime.settings is not settings:
            _runtime = build_runtime(settings)
        return _runtime
