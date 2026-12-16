"""Related occupation families: the families whose stored `family`-view vectors are closest to a family's own.

This is a computation on stored vectors, not a model call: it reads the C1 vectors already in the index, makes no
embedding request of any kind, and never touches the embedder. The similarity table is built once per loaded index.
"""
from __future__ import annotations

import weakref

import numpy as np

from app.state import Index

RELATED_COUNT = 5
SCORE_DECIMALS = 4

# One table per loaded index: (family positions that have a `family` row, their pairwise cosines, position -> table row).
_tables: "weakref.WeakKeyDictionary[Index, tuple[list[int], np.ndarray, dict[int, int]]]" = weakref.WeakKeyDictionary()


def _family_view_table(ix: Index) -> tuple[list[int], np.ndarray, dict[int, int]]:
    cached = _tables.get(ix)
    if cached is not None:
        return cached
    positions: list[int] = []
    rows: list[int] = []
    seen: set[int] = set()
    for row, view in enumerate(ix.row_view):
        position = int(ix.row_family[row])
        if view == "family" and position not in seen:
            seen.add(position)
            positions.append(position)
            rows.append(row)
    vectors = ix.V[rows] if rows else np.zeros((0, ix.V.shape[1]), dtype=np.float32)
    table = (positions, vectors @ vectors.T, {p: i for i, p in enumerate(positions)})
    _tables[ix] = table
    return table


def related_families(ix: Index, family_code: str, count: int = RELATED_COUNT) -> list[dict] | None:
    """The `count` other families nearest by cosine (ties by code ascending); None for an unknown code."""
    position = ix.family_index.get(family_code)
    if position is None:
        return None
    positions, sims, where = _family_view_table(ix)
    own = where.get(position)
    if own is None:
        return []
    candidates = [(-float(sims[own, j]), ix.family_codes[p], p) for j, p in enumerate(positions) if p != position]
    candidates.sort(key=lambda item: (item[0], item[1]))
    out = []
    for negative, _code, p in candidates[:count]:
        family = ix.families[p]
        out.append({
            "family_code": family["code"],
            "family_title": family["title"],
            "division_title": family["division_title"],
            "n_occupations": len(ix.family_occs[p]),
            "score": round(-negative, SCORE_DECIMALS),
        })
    return out
