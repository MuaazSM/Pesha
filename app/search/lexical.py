"""Keyword channel (§6.2): BM25 (a scoring formula, not a model) over one document per occupation."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

from app.search.normalize import tokens


def occupation_doc(occ: dict, roles: list[str] | None = None) -> str:
    """The one BM25 document for an occupation: title + family title + description,
    then any e-Shram job roles for its code (as published), when the `lexical_eshram` flag is on."""
    base = f"{occ['title']} {occ['family_title']} {occ['description']}".strip()
    return " ".join([base, *roles]).strip() if roles else base


def eshram_roles(path: Path) -> dict[str, list[str]]:
    """Every e-Shram job role per occupation code, in S.No order; a missing file gives an empty mapping."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    roles: dict[str, list[str]] = {}
    for row in sorted(rows, key=lambda r: int(r["sno"])):
        roles.setdefault(row["code"], []).append(row["job_role"])
    return roles


def occupation_docs(occupations: list[dict], data_root: Path, use_eshram: bool) -> list[str]:
    """BM25 documents for the occupations, in order. use_eshram=True appends e-Shram job roles
    from data/processed/eshram.jsonl (the dense views are untouched)."""
    roles = eshram_roles(data_root / "data" / "processed" / "eshram.jsonl") if use_eshram else {}
    return [occupation_doc(o, roles.get(o["code"])) for o in occupations]


class BM25Family:
    """BM25Okapi over tokens(doc); family score = maximum over that family's documents."""

    def __init__(self, docs: list[str], doc_family: list[int], n_families: int, k1: float, b: float):
        if len(docs) != len(doc_family):
            raise ValueError("docs and doc_family must have the same length")
        self.doc_family = np.asarray(doc_family, dtype=np.int64)
        self.n_families = int(n_families)
        self.bm25 = BM25Okapi([tokens(doc) for doc in docs], k1=k1, b=b)

    def doc_scores(self, query_tokens: list[str]) -> np.ndarray:
        """One BM25 score per document; zeros for an empty query."""
        if not query_tokens:
            return np.zeros(len(self.doc_family), dtype=np.float64)
        return np.asarray(self.bm25.get_scores(query_tokens), dtype=np.float64)

    def scores(self, query_tokens: list[str]) -> np.ndarray:
        """One score per family: the maximum over its documents, 0 where nothing matches."""
        fam = np.zeros(self.n_families, dtype=np.float64)
        if not query_tokens:
            return fam
        np.maximum.at(fam, self.doc_family, self.doc_scores(query_tokens))
        return fam
