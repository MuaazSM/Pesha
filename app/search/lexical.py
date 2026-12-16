"""Keyword channel (§6.2): BM25 (a scoring formula, not a model) over one document per occupation."""
from __future__ import annotations

import numpy as np
from rank_bm25 import BM25Okapi

from app.search.normalize import tokens


def occupation_doc(occ: dict) -> str:
    """The one BM25 document for an occupation: title + family title + description."""
    return f"{occ['title']} {occ['family_title']} {occ['description']}".strip()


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
