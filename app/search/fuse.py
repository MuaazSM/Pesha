"""Family rankings -> weighted RRF -> state (§6.2, §6.4; App. C reference). numpy only."""
from __future__ import annotations

import math

import numpy as np

RRF_K, TOP_N = 60, 50


def ranks(scores: np.ndarray, positive_only: bool = False, top_n: int = TOP_N) -> dict[int, int]:
    """family index -> 1-based rank for the top top_n. Stable sort: ties keep family-index order everywhere."""
    order = np.argsort(-scores, kind="stable")[:top_n]
    return {int(f): r + 1 for r, f in enumerate(order) if not positive_only or scores[f] > 0}


def fuse(dense: np.ndarray | None = None, bm25: np.ndarray | None = None,
         w_dense: float = 1.0, w_bm25: float = 0.5,
         rrf_k: int = RRF_K, top_n: int = TOP_N) -> list[tuple[int, float]]:
    """Weighted reciprocal rank fusion. Either channel may be None."""
    out: dict[int, float] = {}
    for w, rk in ((w_dense, ranks(dense, top_n=top_n) if dense is not None else {}),
                  (w_bm25, ranks(bm25, True, top_n=top_n) if bm25 is not None else {})):
        for f, r in rk.items():
            out[f] = out.get(f, 0.0) + w / (rrf_k + r)
    return sorted(out.items(), key=lambda kv: -kv[1])


def state(query_ok: bool, dense: np.ndarray | None, t_low: float, model_loading: bool = False) -> str:
    """empty | loading | degraded | low | ok.  Five cards are shown in every state except empty."""
    if not query_ok:
        return "empty"
    if dense is None:
        return "loading" if model_loading else "degraded"
    return "low" if float(dense.max()) < t_low else "ok"


def t_low_from_dev(s1_of_correct_dev_queries) -> float:
    """5th percentile of the best dense score over dev queries whose gold family was in the top 5."""
    return float(np.percentile(np.asarray(s1_of_correct_dev_queries, dtype=np.float64), 5))


def wilson(hits: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval for a proportion; returns (low, high)."""
    if n == 0:
        return (0.0, 0.0)
    p = hits / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))
