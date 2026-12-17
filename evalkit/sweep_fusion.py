"""Q3: pre-registered dev sweep of the BM25 weight in weighted RRF. Dev only, stored vectors only, no model call.

Dev = every gate row plus the E2 rows whose split is "dev"; test rows are dropped as the files are read, before the
index or any vector is loaded. For each dev query the dense family-max scores and the BM25 family scores are computed
once; each grid cell then re-fuses them with app.search.fuse.fuse (the shipped fusion) at w_dense = 1.

Run: python -m evalkit.sweep_fusion  (writes reports/q3_fusion_dev.md; changes no config)
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.search.dense import family_dense
from app.search.fuse import fuse
from app.search.normalize import normalize, tokens
from app.settings import Settings, get_settings
from evalkit.calibrate_margin import dev_queries
from evalkit.systems import EvalIndex, MissingVectorError, QueryVectors, load_index

W_BM25_GRID = (0.0, 0.25, 0.5, 0.75, 1.0)
W_DENSE = 1.0
RRF_K_GRID = (60,)
SHIPPED_W_BM25 = 0.5
SHIPPED_RRF_K = 60
MIN_HIT1_RISE = 0.015     # combined-dev Hit@1, as a fraction (1.5 percentage points)
MAX_HIT5_FALL = 0.005     # combined-dev Hit@5, as a fraction (0.5 percentage points)
GROUPS = ("e2", "gate", "dev")
REPORT = Path("reports") / "q3_fusion_dev.md"
EPS = 1e-12

PREREGISTERED = f"""## Pre-registered rule (fixed before anything was computed)

Data: dev only. Every gate row (all are dev) plus the E2 rows with `split == "dev"`; test-split rows are dropped
when the files are read, before the index or any vector is loaded. AI-written sets (S1, S2) are not used.
System: Full (dense family-max + BM25, weighted RRF via `app.search.fuse.fuse`), shipped index, shipped BM25
documents and parameters, top_n from config, stored query vectors only (no model call).

Grid: w_bm25 in {{{", ".join(f"{w:g}" for w in W_BM25_GRID)}}}, w_dense = {W_DENSE:g}, rrf_k in
{{{", ".join(str(k) for k in RRF_K_GRID)}}}. The shipped cell is w_bm25 = {SHIPPED_W_BM25:g}, rrf_k = {SHIPPED_RRF_K};
it is the baseline for every comparison.

Metrics per cell (family level): Hit@1, Hit@5 and MRR@5, on E2 dev and on the gate separately, and on the combined
dev set (gate + E2 dev).

Adopt a new w_bm25 only if, against the shipped 0.5, all three hold: combined-dev Hit@1 rises by at least
{MIN_HIT1_RISE * 100:g} percentage points; combined-dev Hit@5 falls by no more than {MAX_HIT5_FALL * 100:g} points; gate
Hit@1 does not fall. If several cells qualify, take the one with the highest combined-dev Hit@1; an exact tie there
keeps 0.5 if 0.5 is among them, else the cell nearest 0.5 (then the smaller weight). If none qualifies, keep 0.5.
The report states the decision only; config is not changed here.
"""


@dataclass(frozen=True)
class QueryChannels:
    group: str            # "gate" or "e2"
    gold: int             # gold family index
    dense: np.ndarray     # dense family-max score per family
    bm25: np.ndarray      # BM25 family score per family


def _metrics(ranked: list[list[int]], golds: list[int]) -> dict:
    n = len(golds)
    hit1 = sum(bool(r) and r[0] == g for r, g in zip(ranked, golds))
    hit5 = sum(g in r[:5] for r, g in zip(ranked, golds))
    rr = sum(1.0 / (r[:5].index(g) + 1) for r, g in zip(ranked, golds) if g in r[:5])
    return {"n": n, "hit1_n": hit1, "hit5_n": hit5,
            "hit1": hit1 / n if n else 0.0, "hit5": hit5 / n if n else 0.0, "mrr5": rr / n if n else 0.0}


def sweep_table(queries: list[QueryChannels], w_grid: tuple[float, ...] = W_BM25_GRID,
                k_grid: tuple[int, ...] = RRF_K_GRID, w_dense: float = W_DENSE, top_n: int = 50) -> list[dict]:
    """One row per (rrf_k, w_bm25): metrics for "e2", "gate" and "dev" (both). Pure: no I/O."""
    rows = []
    for k in k_grid:
        for w in w_grid:
            ranked = [[f for f, _ in fuse(q.dense, q.bm25, w_dense=w_dense, w_bm25=w, rrf_k=k, top_n=top_n)]
                      for q in queries]
            row: dict = {"rrf_k": k, "w_bm25": w}
            for group in GROUPS:
                idx = [i for i, q in enumerate(queries) if group == "dev" or q.group == group]
                row[group] = _metrics([ranked[i] for i in idx], [queries[i].gold for i in idx])
            rows.append(row)
    return rows


def decide(table: list[dict]) -> dict:
    """Apply the pre-registered rule to a table from sweep_table."""
    base = next((r for r in table if r["w_bm25"] == SHIPPED_W_BM25 and r["rrf_k"] == SHIPPED_RRF_K), None)
    if base is None:
        raise ValueError("the table has no shipped cell (w_bm25 = 0.5, rrf_k = 60)")

    def qualifies(r: dict) -> bool:
        return (r["dev"]["hit1"] - base["dev"]["hit1"] >= MIN_HIT1_RISE - EPS
                and base["dev"]["hit5"] - r["dev"]["hit5"] <= MAX_HIT5_FALL + EPS
                and r["gate"]["hit1_n"] >= base["gate"]["hit1_n"])

    winners = [r for r in table if r is not base and qualifies(r)]
    chosen = base
    if winners:
        top = max(r["dev"]["hit1_n"] for r in winners)
        best = [r for r in winners if r["dev"]["hit1_n"] == top]
        chosen = min(best, key=lambda r: (abs(r["w_bm25"] - SHIPPED_W_BM25), r["w_bm25"]))
    return {"adopt": chosen is not base, "w_bm25": chosen["w_bm25"], "rrf_k": chosen["rrf_k"],
            "qualifying": [r["w_bm25"] for r in winners]}


def dev_channels(index: EvalIndex, qvecs: QueryVectors, queries: list[dict], settings: Settings) -> list[QueryChannels]:
    fam_idx = {code: i for i, code in enumerate(index.families)}
    out = []
    for row in queries:
        q = qvecs.get(row["text"], settings.q_instr)
        dense = family_dense(index.V, index.row_family, q)
        bm25 = index.bm25.scores(tokens(normalize(row["text"], settings.max_query_chars)))
        group = "gate" if row["id"].startswith("gate") else "e2"
        out.append(QueryChannels(group, fam_idx[str(row["gold_family"])], dense, bm25))
    return out


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def render(table: list[dict], decision: dict, n_gate: int, n_e2: int) -> str:
    lines = ["# Q3: weighted-RRF fusion weights, dev only", "", PREREGISTERED, "## Results", "",
             f"Dev queries: {n_gate + n_e2} (gate {n_gate}, E2 dev {n_e2}). Full system, stored query vectors. "
             "Hit counts in brackets.", "",
             "| rrf_k | w_bm25 | dev Hit@1 | dev Hit@5 | dev MRR@5 | E2 dev Hit@1 | E2 dev Hit@5 | E2 dev MRR@5 "
             "| gate Hit@1 | gate Hit@5 | gate MRR@5 |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in table:
        cells = []
        for g in ("dev", "e2", "gate"):  # same order as the header
            m = r[g]
            cells += [f"{_pct(m['hit1'])} ({m['hit1_n']})", f"{_pct(m['hit5'])} ({m['hit5_n']})", f"{m['mrr5']:.4f}"]
        mark = " (shipped)" if r["w_bm25"] == SHIPPED_W_BM25 and r["rrf_k"] == SHIPPED_RRF_K else ""
        lines.append(f"| {r['rrf_k']} | {r['w_bm25']:g}{mark} | " + " | ".join(cells) + " |")
    d = decision
    qual = ", ".join(f"{w:g}" for w in d["qualifying"]) or "none"
    verdict = (f"Adopt w_bm25 = {d['w_bm25']:g}." if d["adopt"] else
               "Keep w_bm25 = 0.5: no cell meets the pre-registered rule.")
    lines += ["", "## Decision", "", f"Cells meeting all three conditions: {qual}.", "",
              verdict + " This report changes no code or config; adopting would be a separate task.", ""]
    return "\n".join(lines)


def main() -> int:
    settings = get_settings()
    root = settings.data_root
    out = root / REPORT
    out.write_text("# Q3: weighted-RRF fusion weights, dev only\n\n" + PREREGISTERED,
                   encoding="utf-8")  # the rule is on disk before anything is computed
    queries = dev_queries(root)
    if not queries:
        print("sweep_fusion: no dev queries (eval/gate.jsonl, eval/e2.jsonl dev split)", file=sys.stderr)
        return 1
    try:
        index = load_index(settings)
        channels = dev_channels(index, QueryVectors.load(root), queries, settings)
    except (FileNotFoundError, ValueError, KeyError, MissingVectorError) as exc:
        print(f"sweep_fusion: {exc}", file=sys.stderr)
        return 1
    table = sweep_table(channels, top_n=settings.top_n)
    decision = decide(table)
    n_gate = sum(c.group == "gate" for c in channels)
    out.write_text(render(table, decision, n_gate, len(channels) - n_gate), encoding="utf-8")
    for r in table:
        print(f"w_bm25 {r['w_bm25']:g}: dev Hit@1 {_pct(r['dev']['hit1'])} Hit@5 {_pct(r['dev']['hit5'])} "
              f"gate Hit@1 {r['gate']['hit1_n']}/{r['gate']['n']}")
    print(f"adopt {decision['adopt']}, w_bm25 {decision['w_bm25']:g} -> {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
