"""Q2: does a top-1 vs top-2 dense margin make "ok/low" more honest? Pre-registered, dev only. Stored vectors only.

Dev = every gate row plus the E2 rows whose split is "dev"; test rows are dropped before anything else is loaded.
For each dev query on the Full system: top_dense = the best family dense score (the score the shipped state uses),
margin = dense family-max score of the fused top-1 family minus that of the fused top-2 family.

Run: python -m evalkit.calibrate_margin  (writes reports/q2_margin_dev.md; changes no config)
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.search.dense import family_dense
from app.settings import Settings, get_settings
from evalkit.systems import EvalIndex, MissingVectorError, QueryVectors, load_index, read_jsonl, run_query

GRID = (0.0, 0.0025, 0.005, 0.0075, 0.01, 0.0125, 0.015, 0.02, 0.025, 0.03, 0.04, 0.05)
MAX_CORRECT_OK_DROP = 0.05   # percentage points (as a fraction) relative to m = 0
MIN_WRONG_OK_FALL = 0.20     # relative fall in wrong-but-ok versus m = 0
REPORT = Path("reports") / "q2_margin_dev.md"

PREREGISTERED = f"""## Pre-registered rule (fixed before anything was computed)

Data: dev only. Every gate row (all are dev) plus the E2 rows with `split == "dev"`; test-split rows are dropped
when the files are read, before the index or any vector is loaded. AI-written sets (S1, S2) are not used.
System: Full (dense + BM25, weighted RRF), shipped index and settings, stored query vectors only (no model call).

Scores per query: `top_dense` = the best family dense score (the score the shipped ok/low state uses);
`margin` = dense family-max score of the fused top-1 family minus that of the fused top-2 family.

Rule for margin m: a query is "ok" iff `top_dense >= T_low` and `margin >= m`; otherwise "low".
The row m = 0 is the shipped rule (no margin condition); it is the baseline for every comparison.
Grid: m in {{{", ".join(f"{m:g}" for m in GRID)}}}.

For each m: share of queries marked ok, Hit@1 within ok, Hit@1 within low, and wrong-but-ok (top-1 wrong and ok).

Choice: m* = the largest m in the grid whose share of correct top-1 answers marked ok is at most
{MAX_CORRECT_OK_DROP * 100:g} percentage points below the m = 0 share. Adopt m* only if m* > 0 and wrong-but-ok at m*
is at least {MIN_WRONG_OK_FALL * 100:g}% below wrong-but-ok at m = 0. Otherwise recommend not adopting.
"""


@dataclass(frozen=True)
class DevPoint:
    correct: bool      # Full top-1 family == gold family
    top_dense: float   # best family dense score
    margin: float      # dense(fused top-1) - dense(fused top-2)


def is_ok(p: DevPoint, t_low: float, m: float) -> bool:
    """m = 0 is the shipped rule: no margin condition."""
    return p.top_dense >= t_low and (m == 0 or p.margin >= m)


def _rate(hits: int, n: int) -> float | None:
    return hits / n if n else None


def margin_table(points: list[DevPoint], t_low: float, grid: tuple[float, ...] = GRID) -> list[dict]:
    """One row per m: counts and shares for the rule "ok iff top_dense >= t_low and margin >= m"."""
    n = len(points)
    n_correct = sum(p.correct for p in points)
    rows = []
    for m in grid:
        ok = [p for p in points if is_ok(p, t_low, m)]
        low = [p for p in points if not is_ok(p, t_low, m)]
        ok_hit = sum(p.correct for p in ok)
        low_hit = sum(p.correct for p in low)
        rows.append({"m": m, "n": n, "n_ok": len(ok), "n_low": len(low),
                     "ok_share": _rate(len(ok), n), "hit1_ok": _rate(ok_hit, len(ok)),
                     "hit1_low": _rate(low_hit, len(low)), "correct_ok": ok_hit,
                     "correct_ok_share": _rate(ok_hit, n_correct), "wrong_ok": len(ok) - ok_hit})
    return rows


def decide(table: list[dict]) -> dict:
    """Apply the pre-registered choice to a table from margin_table (its first row must be m = 0)."""
    base = table[0]
    if base["m"] != 0:
        raise ValueError("the first row of the table must be m = 0")
    base_share = base["correct_ok_share"] or 0.0
    qualifying = [r for r in table if base_share - (r["correct_ok_share"] or 0.0) <= MAX_CORRECT_OK_DROP + 1e-12]
    best = max(qualifying, key=lambda r: r["m"])
    fall = (base["wrong_ok"] - best["wrong_ok"]) / base["wrong_ok"] if base["wrong_ok"] else 0.0
    adopt = best["m"] > 0 and base["wrong_ok"] > 0 and fall >= MIN_WRONG_OK_FALL - 1e-12
    return {"m_star": best["m"], "adopt": adopt, "wrong_ok_before": base["wrong_ok"],
            "wrong_ok_after": best["wrong_ok"], "wrong_ok_fall": fall,
            "ok_share_before": base["ok_share"], "ok_share_after": best["ok_share"]}


def dev_queries(root: Path) -> list[dict]:
    """Gate rows plus E2 dev rows; every other split is dropped as each line is read."""
    rows: list[dict] = []
    for name, keep_all in (("gate.jsonl", True), ("e2.jsonl", False)):
        path = root / "eval" / name
        if path.exists():
            rows += [r for r in read_jsonl(path) if keep_all or r.get("split") == "dev"]
    return sorted(rows, key=lambda r: r["id"])


def dev_points(index: EvalIndex, qvecs: QueryVectors, queries: list[dict], settings: Settings) -> list[DevPoint]:
    fam_idx = {code: i for i, code in enumerate(index.families)}
    points = []
    for row in queries:
        q = qvecs.get(row["text"], settings.q_instr)
        dense = family_dense(index.V, index.row_family, q)
        _, ranked = run_query(index, q, row["text"], settings, None)
        full = ranked["full"]
        margin = float(dense[fam_idx[full[0]]] - dense[fam_idx[full[1]]]) if len(full) > 1 else float("inf")
        points.append(DevPoint(bool(full) and full[0] == str(row["gold_family"]), float(dense.max()), margin))
    return points


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x * 100:.1f}%"


def render(table: list[dict], decision: dict, t_low: float, n_gate: int, n_e2: int) -> str:
    lines = ["# Q2: top-1 vs top-2 dense margin for the ok/low state, dev only", "", PREREGISTERED,
             "## Results", "",
             f"Dev queries: {n_gate + n_e2} (gate {n_gate}, E2 dev {n_e2}). T_low = {t_low:.4f} "
             "(config/thresholds.json, unchanged). Full system, stored query vectors.", "",
             "| m | ok | ok share | Hit@1 within ok | Hit@1 within low | correct marked ok | wrong-but-ok |",
             "|---|---|---|---|---|---|---|"]
    for r in table:
        lines.append(f"| {r['m']:g} | {r['n_ok']} / {r['n']} | {_pct(r['ok_share'])} | {_pct(r['hit1_ok'])} | "
                     f"{_pct(r['hit1_low'])} | {r['correct_ok']} ({_pct(r['correct_ok_share'])}) | {r['wrong_ok']} |")
    d = decision
    verdict = (f"Adopt m* = {d['m_star']:g}." if d["adopt"] else
               "Do not adopt: no margin meets the pre-registered rule.")
    lines += ["", "## Decision", "",
              f"m* = {d['m_star']:g}. Wrong-but-ok {d['wrong_ok_before']} at m = 0, {d['wrong_ok_after']} at m* "
              f"(fall {d['wrong_ok_fall'] * 100:.1f}%; required {MIN_WRONG_OK_FALL * 100:g}%). "
              f"Ok share {_pct(d['ok_share_before'])} at m = 0, {_pct(d['ok_share_after'])} at m*.", "",
              verdict + " This report changes no code, config or threshold; adopting would be a separate task.", ""]
    return "\n".join(lines)


def main() -> int:
    settings = get_settings()
    root = settings.data_root
    out = root / REPORT
    out.write_text("# Q2: top-1 vs top-2 dense margin for the ok/low state, dev only\n\n" + PREREGISTERED,
                   encoding="utf-8")  # the rule is on disk before anything is computed
    queries = dev_queries(root)
    if not queries:
        print("calibrate_margin: no dev queries (eval/gate.jsonl, eval/e2.jsonl dev split)", file=sys.stderr)
        return 1
    try:
        index = load_index(settings)
        points = dev_points(index, QueryVectors.load(root), queries, settings)
    except (FileNotFoundError, ValueError, MissingVectorError) as exc:
        print(f"calibrate_margin: {exc}", file=sys.stderr)
        return 1
    table = margin_table(points, settings.t_low)
    decision = decide(table)
    n_gate = sum(r["id"].startswith("gate") for r in queries)
    out.write_text(render(table, decision, settings.t_low, n_gate, len(queries) - n_gate), encoding="utf-8")
    print(f"dev queries {len(queries)}, m* {decision['m_star']:g}, wrong-but-ok {decision['wrong_ok_before']} -> "
          f"{decision['wrong_ok_after']}, adopt {decision['adopt']} -> {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
