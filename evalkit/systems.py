"""The three evaluated systems (§8.3): BM25, Dense, Full. Stored query vectors only.

Every query vector comes from eval/query_vectors.f16.npy, looked up by
cache_key(text, q_instr). A missing vector raises MissingVectorError; nothing here calls a model,
so a clean clone with no key reproduces every number (F12).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from app.embed.base import cache_key, normalize_rows
from app.search.dense import family_dense
from app.search.fuse import fuse
from app.search.lexical import BM25Family, occupation_docs
from app.search.normalize import normalize, tokens
from app.settings import Settings

SYSTEMS = ("bm25", "dense", "full")


class MissingVectorError(KeyError):
    """A query has no stored vector. Run `make cache`; never embed on the fly during evaluation."""


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


@dataclass
class EvalIndex:
    families: list[str]
    family_title: dict[str, str]
    V: np.ndarray
    row_family: np.ndarray
    in_eval: np.ndarray
    bm25: BM25Family


def index_files(root: Path) -> list[Path]:
    return [root / "index" / "vectors.f16.npy", root / "index" / "vector_meta.jsonl",
            root / "data" / "processed" / "occupations.jsonl", root / "data" / "processed" / "families.jsonl"]


def load_index(settings: Settings) -> EvalIndex:
    """The shipped index plus the BM25 documents the service uses (one per occupation)."""
    root = settings.data_root
    missing = [str(p.relative_to(root)) for p in index_files(root) if not p.exists()]
    if missing:
        raise FileNotFoundError("missing: " + ", ".join(missing))
    V = np.load(root / "index" / "vectors.f16.npy").astype(np.float32)
    meta = sorted(read_jsonl(root / "index" / "vector_meta.jsonl"), key=lambda m: m["row"])
    if len(meta) != V.shape[0]:
        raise ValueError(f"vector_meta has {len(meta)} rows, vectors have {V.shape[0]}")
    occupations = sorted(read_jsonl(root / "data" / "processed" / "occupations.jsonl"), key=lambda o: o["code"])
    family_rows = read_jsonl(root / "data" / "processed" / "families.jsonl")
    family_title = {f["code"]: f["title"] for f in family_rows}
    for occ in occupations:
        family_title.setdefault(occ["family_code"], occ["family_title"])
    codes = set(family_title) | {m["family"] for m in meta}
    families = sorted(codes)
    fam_idx = {code: i for i, code in enumerate(families)}
    row_family = np.asarray([fam_idx[m["family"]] for m in meta], dtype=np.int64)
    in_eval = np.asarray([bool(m["in_eval"]) for m in meta], dtype=bool)
    bm25 = BM25Family(occupation_docs(occupations, root, settings.lexical_eshram),
                      [fam_idx[o["family_code"]] for o in occupations], len(families),
                      k1=settings.bm25_k1, b=settings.bm25_b)
    return EvalIndex(families, family_title, V, row_family, in_eval, bm25)


@dataclass
class QueryVectors:
    by_key: dict[str, int]
    vectors: np.ndarray

    @classmethod
    def load(cls, root: Path) -> "QueryVectors":
        meta_path = root / "eval" / "query_meta.jsonl"
        vec_path = root / "eval" / "query_vectors.f16.npy"
        if not meta_path.exists() or not vec_path.exists():
            return cls({}, np.zeros((0, 0), dtype=np.float32))
        vectors = normalize_rows(np.load(vec_path).astype(np.float32))  # same rescaling as the run-time cache
        by_key = {m["key"]: int(m["row"]) for m in read_jsonl(meta_path)}
        return cls(by_key, vectors)

    def get(self, text: str, instruction: str) -> np.ndarray:
        key = cache_key(normalize(text), instruction)  # stored under the normalised text (embed_queries)
        if key not in self.by_key:
            raise MissingVectorError(f"no stored vector for query {text!r}")
        return self.vectors[self.by_key[key]]

    def missing(self, texts: list[str], instruction: str) -> list[str]:
        return [t for t in texts if cache_key(normalize(t), instruction) not in self.by_key]


@dataclass
class QueryResult:
    id: str
    text: str
    gold: str
    best_dense: float
    ranked: dict[str, list[str]] = field(default_factory=dict)  # system -> family codes, best first


def _dense_order(scores: np.ndarray, top_n: int) -> list[int]:
    return [int(i) for i in np.argsort(-scores, kind="stable")[:top_n]]


def _bm25_order(scores: np.ndarray, top_n: int) -> list[int]:
    return [i for i in _dense_order(scores, top_n) if scores[i] > 0]


def run_query(index: EvalIndex, q: np.ndarray, text: str, settings: Settings,
              row_mask: np.ndarray | None) -> tuple[float, dict[str, list[str]]]:
    dense = family_dense(index.V, index.row_family, q, row_mask=row_mask)
    bm25 = index.bm25.scores(tokens(normalize(text, settings.max_query_chars)))
    fused = fuse(dense, bm25, w_dense=settings.w_dense, w_bm25=settings.w_bm25,
                 rrf_k=settings.rrf_k, top_n=settings.top_n)
    fam = index.families
    ranked = {
        "bm25": [fam[i] for i in _bm25_order(bm25, settings.top_n)],
        "dense": [fam[i] for i in _dense_order(dense, settings.top_n)],
        "full": [fam[i] for i, _ in fused],
    }
    return float(dense.max()), ranked


def run_set(index: EvalIndex, qvecs: QueryVectors, queries: list[dict], settings: Settings,
            hide_hindi: bool = False) -> list[QueryResult]:
    """Rank families for every query, in id order. hide_hindi=True masks rows with in_eval false (E1)."""
    row_mask = index.in_eval if hide_hindi else None
    out = []
    for row in sorted(queries, key=lambda r: r["id"]):
        q = qvecs.get(row["text"], settings.q_instr)
        best, ranked = run_query(index, q, row["text"], settings, row_mask)
        out.append(QueryResult(row["id"], row["text"], str(row["gold_family"]), best, ranked))
    return out
