"""One search request (PRD App. G, block G3): normalise, embed, dense + BM25, weighted RRF, state."""
from __future__ import annotations

import time
from typing import Any

import numpy as np

from app.search import fuse as fuse_mod
from app.search.dense import family_dense, occupation_dense
from app.search.normalize import detect_script, normalize, query_ok, tokens
from app.settings import Settings
from pipeline.build_records import is_catchall  # the one title rule (PRD §3 A4); stdlib-only module

NOTICES = {"low": "MSG_LOW", "degraded": "MSG_DEGRADED", "loading": "MSG_LOADING", "empty": "MSG_EMPTY"}
# Scripts with measured accuracy: those in the gate set (latin, devanagari). AI-written sets (S1, S2) never count:
# a script leaves this list only when real, blind-labelled descriptions (E3) measure it.
MEASURED_SCRIPTS = ("latin", "devanagari")
EVIDENCE_CHARS = 90  # the evidence line shows the first 90 characters of the stored text (PRD §3 A5)


def _ms(start: float, end: float) -> int:
    return int(round((end - start) * 1000))


class SearchService:
    def __init__(self, settings: Settings, index: Any, chain: Any):
        self.settings = settings
        self.index = index
        self.chain = chain
        self.family_catchall = [self._family_is_catchall(f) for f in range(len(index.families))]

    def _family_is_catchall(self, f: int) -> bool:
        """A family is catch-all when its title is, or when every one of its occupations is (PRD §3 A4)."""
        members = [self.index.occupations[i] for i in self.index.family_occs[f]]
        return is_catchall(self.index.families[f]["title"]) or (
            bool(members) and all(bool(o.get("is_catchall")) for o in members))

    def search(self, q: str, compare: bool = False) -> dict:
        start = time.perf_counter()
        query = self._query(q)
        if not query_ok(query["normalized"]):
            return self._empty(query, start)
        embed_start = time.perf_counter()
        vector, source = self.chain.embed_query(query["normalized"])
        return self._ranked(query, vector, source, compare, start, embed_start)

    def search_many(self, lines: list[str]) -> list[dict]:
        """One /api/search response per line, ranked by the same function; every cache miss is embedded in one pass."""
        start = time.perf_counter()
        queries = [self._query(q) for q in lines]
        todo = [i for i, query in enumerate(queries) if query_ok(query["normalized"])]
        embed_start = time.perf_counter()
        embedded = self.chain.embed_queries([queries[i]["normalized"] for i in todo]) if todo else []
        answers: list[dict | None] = [None] * len(queries)
        for i, (vector, source) in zip(todo, embedded):
            answers[i] = self._ranked(queries[i], vector, source, False, start, embed_start)
        return [answer if answer is not None else self._empty(query, start)
                for answer, query in zip(answers, queries)]

    def _query(self, q: str) -> dict:
        norm = normalize(q, self.settings.max_query_chars)
        return {"raw": q, "normalized": norm, "script": detect_script(norm)}

    def _empty(self, query: dict, start: float) -> dict:
        return self._response(query, "empty", "none", [], None, 0, 0, start)

    def _ranked(self, query: dict, vector: np.ndarray | None, source: str, compare: bool,
                start: float, embed_start: float) -> dict:
        """Dense + BM25, weighted RRF and the state for one normalised query and its vector (or none)."""
        embed_end = time.perf_counter()
        doc_scores, bm25_fam = self._bm25(tokens(query["normalized"]))
        if vector is None:
            keyword = self._keyword_results(doc_scores, bm25_fam)
            state = fuse_mod.state(True, None, self.settings.t_low, bool(self.chain.loading))
            results = keyword
        else:
            dense_fam, results = self._fused_results(vector, bm25_fam)
            state = fuse_mod.state(True, dense_fam, self.settings.t_low, bool(self.chain.loading))
            keyword = self._keyword_results(doc_scores, bm25_fam) if compare else None
        if not compare:
            keyword = None
        end = time.perf_counter()
        return self._response(query, state, source, results, keyword,
                              _ms(embed_start, embed_end), _ms(embed_end, end), start)

    def _bm25(self, query_tokens: list[str]) -> tuple[np.ndarray, np.ndarray]:
        bm25 = self.index.bm25
        doc_scores = bm25.doc_scores(query_tokens)
        family = np.zeros(bm25.n_families, dtype=np.float64)
        np.maximum.at(family, bm25.doc_family, doc_scores)
        return doc_scores, family

    def _fuse(self, dense: np.ndarray | None, bm25: np.ndarray) -> list[tuple[int, float]]:
        s = self.settings
        return fuse_mod.fuse(dense, bm25, s.w_dense, s.w_bm25, s.rrf_k, s.top_n)

    def _fused_results(self, vector: np.ndarray, bm25_fam: np.ndarray) -> tuple[np.ndarray, list[dict]]:
        ix = self.index
        dense_fam = family_dense(ix.V, ix.row_family, vector)
        occ_dense = occupation_dense(ix.V, ix.row_occ, vector, len(ix.occupations))
        results = self._cards(self._fuse(dense_fam, bm25_fam), occ_dense, dense_fam, dense_fam, bm25_fam,
                              row_sims=ix.V @ vector)
        return dense_fam, results

    def _keyword_results(self, doc_scores: np.ndarray, bm25_fam: np.ndarray) -> list[dict]:
        return self._cards(self._fuse(None, bm25_fam), doc_scores, None, None, bm25_fam)

    def _cards(self, fused: list[tuple[int, float]], occ_scores: np.ndarray, dense_scores: np.ndarray | None,
               dense_for_rank: np.ndarray | None, bm25_fam: np.ndarray,
               row_sims: np.ndarray | None = None) -> list[dict]:
        s, ix = self.settings, self.index
        dense_ranks = fuse_mod.ranks(dense_for_rank, top_n=s.top_n) if dense_for_rank is not None else {}
        bm25_ranks = fuse_mod.ranks(bm25_fam, True, top_n=s.top_n)
        cards = []
        for rank, (f, rrf) in enumerate(fused[: s.k_families], start=1):
            family = ix.families[f]
            members = sorted(ix.family_occs[f], key=lambda i: (-float(occ_scores[i]), ix.occupations[i]["code"]))
            cards.append({
                "rank": rank,
                "family_code": family["code"],
                "family_title": family["title"],
                "division_code": family["division_code"],
                "division_title": family["division_title"],
                "score": {"dense": None if dense_scores is None else round(float(dense_scores[f]), 4),
                          "rrf": round(float(rrf), 6)},
                "dense_rank": dense_ranks.get(f),
                "bm25_rank": bm25_ranks.get(f),
                "occupations": [self._occupation(i, occ_scores, dense_scores is not None)
                                for i in members[: s.k_occupations]],
                "n_occupations": len(members),
                "is_catchall": self.family_catchall[f],
                "evidence": self._evidence(f, row_sims, members[0] if members else None),
                "eshram_best": self._eshram_best(f, occ_scores, dense_scores is not None),
            })
        return cards

    def _evidence(self, f: int, row_sims: np.ndarray | None, best_occ: int | None) -> dict:
        """Display only: the stored text of the family's best dense row, or the best-matching occupation title."""
        ix = self.index
        if row_sims is not None:
            rows = ix.family_rows[f]
            row = int(rows[int(np.argmax(row_sims[rows]))])
            return {"view": ix.row_view[row], "text": ix.row_text[row][:EVIDENCE_CHARS]}
        title = ix.occupations[best_occ]["title"] if best_occ is not None else ""
        return {"view": "keyword", "text": title}

    def _occupation(self, i: int, occ_scores: np.ndarray, with_dense: bool) -> dict:
        occ = self.index.occupations[i]
        return {"code": occ["code"], "title": occ["title"],
                "dense": round(float(occ_scores[i]), 4) if with_dense else None,
                "has_description": bool(occ.get("description")),
                "is_catchall": bool(occ.get("is_catchall")),
                "eshram": self._eshram(occ["code"])}

    def _eshram_best(self, f: int, occ_scores: np.ndarray, with_dense: bool) -> dict | None:
        """Display only: the family's e-Shram-listed occupation closest to the query, among ALL its occupations.

        With dense scores (occupation_dense scores every occupation from the stored vectors already in memory, so
        no further model call): highest occupation dense score, ties to the lowest code. Without dense scores
        (degraded or loading; also the keyword comparison list): the family's occupation order as published, i.e.
        the lowest e-Shram-listed code, and `dense` is null. None when no occupation of the family is listed.
        """
        ix = self.index
        listed = [i for i in ix.family_occs[f] if ix.occupations[i]["code"] in ix.eshram]
        if not listed:
            return None
        if with_dense:
            best = min(listed, key=lambda i: (-float(occ_scores[i]), ix.occupations[i]["code"]))
        else:
            best = min(listed, key=lambda i: ix.occupations[i]["code"])
        occ = ix.occupations[best]
        role = ix.eshram[occ["code"]]
        return {"code": occ["code"], "title": occ["title"], "job_role": role["job_role"], "sector": role["sector"],
                "dense": round(float(occ_scores[best]), 4) if with_dense else None}

    def _eshram(self, code: str) -> dict | None:
        """Display only: the e-Shram job role and sector listed for this code; never used in ranking."""
        role = self.index.eshram.get(code)
        return dict(role) if role else None

    def _response(self, query: dict, state: str, source: str, results: list[dict], keyword: list[dict] | None,
                  embed_ms: int, search_ms: int, start: float) -> dict:
        script = query["script"]
        banners = ["MSG_UNMEASURED"] if script not in MEASURED_SCRIPTS + ("none",) and state != "empty" else []
        return {
            "query": query,
            "state": state,
            "notice": NOTICES.get(state),
            "banners": banners,
            "embed_source": source,
            "results": results,
            "keyword_results": keyword,
            "timing_ms": {"embed": embed_ms, "search": search_ms, "total": _ms(start, time.perf_counter())},
        }
