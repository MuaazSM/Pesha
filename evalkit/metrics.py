"""Family-level metrics (§8.3): Hit@1, Hit@5, n and a 95% Wilson interval (App. C)."""
from __future__ import annotations

from app.search.fuse import wilson


def proportion(hits: int, n: int) -> dict:
    low, high = wilson(hits, n)
    return {"hits": hits, "n": n, "rate": round(hits / n, 4) if n else 0.0,
            "wilson": [round(low, 4), round(high, 4)]}


def hit_at(ranked: list[str], gold: str, k: int) -> bool:
    return gold in ranked[:k]


def hit_metrics(rankings: list[list[str]], golds: list[str]) -> dict:
    """{"n", "hit1", "hit5"}; each hit entry is a proportion with its Wilson interval."""
    if len(rankings) != len(golds):
        raise ValueError("rankings and golds must have the same length")
    n = len(golds)
    return {
        "n": n,
        "hit1": proportion(sum(hit_at(r, g, 1) for r, g in zip(rankings, golds)), n),
        "hit5": proportion(sum(hit_at(r, g, 5) for r, g in zip(rankings, golds)), n),
    }
