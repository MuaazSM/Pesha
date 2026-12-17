"""Q4: how good is the order of occupations inside the right family? Dev only, stored vectors only, no model call.

E2 rows are read and every row whose split is not "dev" is dropped first. Each dev row's NCO-2004 code is then
recovered by walking data/raw/index2004.csv with the E2 builder's own rules (pipeline/build_eval.py: valid code,
code in the title table's `nco2004` column, one family, non-empty key, key not a 2015 title in that family, first
line per key); index lines whose key splits to test are skipped there, so no test row is used. A row is kept when its
2004 code matches exactly one 2015 occupation (that occupation is the gold) and the Full system ranks the gold family
first. Three orders of the gold family's occupations are compared on those rows: the shipped order
(occupation dense score, then code, as app/search/service.py), code order, and BM25 document-score order (the
service's keyword order).

Run: python -m evalkit.occupation_order  (writes reports/q4_occupation_dev.md; changes no code or config)
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.search.dense import occupation_dense
from app.search.normalize import normalize, tokens
from app.settings import Settings, get_settings
from evalkit.metrics import proportion
from evalkit.systems import EvalIndex, MissingVectorError, QueryVectors, load_index, read_jsonl, run_query
from pipeline.build_eval import NCO2004_RE, cell_codes, families_by_2004, read_csv, split_for, title_key, \
    title_keys_by_family

REPORT = Path("reports") / "q4_occupation_dev.md"
ORDERS = ("shipped", "code", "bm25")
ORDER_LABELS = {"shipped": "Shipped (occupation dense score)", "code": "Code order (lowest code first)",
                "bm25": "BM25 document score"}
K_SHOWN = 3            # occupations shown per family card (config k_occupations)
MIN_HIT1_GAIN = 0.05   # 5 percentage points

PREREGISTERED = f"""## Pre-registered rule (fixed before anything was computed)

Data: E2 rows with `split == "dev"` only; every other row is dropped as `eval/e2.jsonl` is read, before anything
else. Each dev row's NCO-2004 code is recovered exactly as the E2 builder (`pipeline/build_eval.py`) derives it:
walk `data/raw/index2004.csv` in order; keep a line when its code matches `NNNN.NN`, appears in the NCO-2015 title
table's `nco2004` column (`data/processed/occupations.jsonl`, `;`-separated cells), all matching 2015 occupations
are in one family, its title key is non-empty and is not the key of a 2015 title in that family; the first line per
key wins. Lines whose key splits to test are skipped. The recovered dev rows must equal the dev rows of
`eval/e2.jsonl` (same titles, same gold families, same order) or the run stops.

Rows measured: those whose 2004 code appears in the `nco2004` cell of exactly one 2015 occupation (the gold
occupation), and among them only those where the Full system (dense family-max + BM25, weighted RRF, shipped index
and config, stored query vectors, no model call) ranks the gold family first. AI-written sets are not used.

Orders of the gold family's occupations: the shipped order (occupation dense score = maximum over the occupation's
rows, ties by code, as `app/search/service.py`); baseline (a) code order (lowest code first); baseline (b) BM25
document-score order (one BM25 document per occupation, as the service's keyword order; ties by code).
Metrics: occupation Hit@1 and Hit@{K_SHOWN} for each order, with 95% Wilson intervals; the share of measured rows
whose gold occupation is the family's catch-all (`is_catchall`).

No decision to change the product is taken here. The within-family order is called 'better than code order' only
if its Hit@1 exceeds code order's by at least 5 points with non-overlapping 95% Wilson intervals; otherwise the
product keeps saying the order is not measured as a pick.
"""


# ---------- pure functions ----------

def occupations_by_2004(occupations: list[dict]) -> dict[str, list[str]]:
    """NCO-2004 code -> sorted 2015 occupation codes whose `nco2004` cell lists it (same parsing as the builder)."""
    out: dict[str, set[str]] = {}
    for occ in occupations:
        for code in cell_codes(occ.get("nco2004", "")):
            out.setdefault(code, set()).add(occ["code"])
    return {code: sorted(occs) for code, occs in out.items()}


def dev_rows_with_code(index_rows: list[dict[str, str]], occupations: list[dict]) -> list[dict]:
    """The E2 builder's kept lines, dev keys only, in index order, each with its NCO-2004 code."""
    by_code = families_by_2004(occupations)
    keys_2015 = title_keys_by_family(occupations)
    seen: set[str] = set()
    out: list[dict] = []
    for line in index_rows:
        code = (line.get("nco2004") or "").strip()
        title = (line.get("title") or "").strip()
        if not NCO2004_RE.match(code):
            continue
        families = by_code.get(code)
        if not families or len(families) > 1:
            continue
        family = next(iter(families))
        key = title_key(title)
        if not key or split_for(key) != "dev":
            continue  # a test key is never kept as dev; skipping it cannot change the first dev line per key
        if key in keys_2015.get(family, set()) or key in seen:
            continue
        seen.add(key)
        out.append({"text": title, "gold_family": family, "nco2004": code})
    return out


def attach_codes(e2_dev: list[dict], derived: list[dict]) -> list[dict]:
    """Pair each E2 dev row (in id order) with its derived code; raise if the two lists disagree."""
    rows = sorted(e2_dev, key=lambda r: r["id"])
    if len(rows) != len(derived):
        raise ValueError(f"E2 dev has {len(rows)} rows, the builder's rules give {len(derived)}")
    out = []
    for row, d in zip(rows, derived):
        if row["text"] != d["text"] or str(row["gold_family"]) != d["gold_family"]:
            raise ValueError(f"E2 dev row {row['id']} does not match the builder's rules ({d['text']!r})")
        out.append({**row, "nco2004": d["nco2004"]})
    return out


def single_occupation_rows(rows: list[dict], by_2004: dict[str, list[str]]) -> list[dict]:
    """Rows whose 2004 code maps to exactly one 2015 occupation, with that code as `gold_occupation`."""
    return [{**r, "gold_occupation": by_2004[r["nco2004"]][0]}
            for r in rows if len(by_2004.get(r["nco2004"], [])) == 1]


def score_order(members: list[str], scores: dict[str, float]) -> list[str]:
    """Highest score first, ties by lowest code (the service's member sort)."""
    return sorted(members, key=lambda c: (-float(scores[c]), c))


def code_order(members: list[str]) -> list[str]:
    return sorted(members)


def occupation_hits(orders: list[list[str]], golds: list[str], k: int = K_SHOWN) -> dict:
    """{"n", "hit1", "hit<k>"}; each hit entry is a proportion with its Wilson interval."""
    if len(orders) != len(golds):
        raise ValueError("orders and golds must have the same length")
    n = len(golds)
    return {"n": n,
            "hit1": proportion(sum(bool(o) and o[0] == g for o, g in zip(orders, golds)), n),
            f"hit{k}": proportion(sum(g in o[:k] for o, g in zip(orders, golds)), n)}


def better_than_code(within: dict, code: dict) -> bool:
    """Pre-registered: Hit@1 at least 5 points higher and the 95% Wilson intervals do not overlap."""
    gain = within["hit1"]["rate"] - code["hit1"]["rate"]
    return gain >= MIN_HIT1_GAIN - 1e-9 and within["hit1"]["wilson"][0] > code["hit1"]["wilson"][1]


def catchall_share(golds: list[str], catchall: dict[str, bool]) -> dict:
    return proportion(sum(bool(catchall.get(g)) for g in golds), len(golds))


# ---------- I/O ----------

@dataclass
class Measured:
    n_dev: int
    n_single: int
    golds: list[str]
    orders: dict[str, list[list[str]]]


def _row_occ(root: Path, occupations: list[dict]) -> np.ndarray:
    occ_index = {o["code"]: i for i, o in enumerate(occupations)}
    meta = sorted(read_jsonl(root / "index" / "vector_meta.jsonl"), key=lambda m: m["row"])
    return np.asarray([occ_index[m["target"]] if m["level"] == "occupation" else -1 for m in meta], dtype=np.int64)


def measure(index: EvalIndex, qvecs: QueryVectors, rows: list[dict], occupations: list[dict],
            settings: Settings, n_dev: int) -> Measured:
    root = settings.data_root
    row_occ = _row_occ(root, occupations)
    codes = [o["code"] for o in occupations]  # same order as the BM25 documents in load_index
    members: dict[str, list[str]] = {}
    for o in occupations:
        members.setdefault(o["family_code"], []).append(o["code"])
    golds: list[str] = []
    orders: dict[str, list[list[str]]] = {name: [] for name in ORDERS}
    for row in sorted(rows, key=lambda r: r["id"]):
        q = qvecs.get(row["text"], settings.q_instr)
        _, ranked = run_query(index, q, row["text"], settings, None)
        if not ranked["full"] or ranked["full"][0] != str(row["gold_family"]):
            continue
        fam = members[str(row["gold_family"])]
        dense = occupation_dense(index.V, row_occ, q, len(codes))
        bm25 = index.bm25.doc_scores(tokens(normalize(row["text"], settings.max_query_chars)))
        dense_by = {c: float(dense[i]) for i, c in enumerate(codes)}
        bm25_by = {c: float(bm25[i]) for i, c in enumerate(codes)}
        golds.append(row["gold_occupation"])
        orders["shipped"].append(score_order(fam, dense_by))
        orders["code"].append(code_order(fam))
        orders["bm25"].append(score_order(fam, bm25_by))
    return Measured(n_dev, len(rows), golds, orders)


def _ci(p: dict) -> str:
    lo, hi = p["wilson"]
    return f"{p['rate'] * 100:.1f}% ({p['hits']}/{p['n']}; 95% CI {lo * 100:.1f}-{hi * 100:.1f}%)"


def render(m: Measured, results: dict[str, dict], share: dict, verdict: bool) -> str:
    n = len(m.golds)
    lines = ["# Q4: order of occupations inside the right family, dev only", "", PREREGISTERED, "## Results", "",
             f"E2 dev rows: {m.n_dev}. With a 2004 code that maps to exactly one 2015 occupation: {m.n_single}. "
             f"Of those, Full ranks the gold family first: {n} (the measured rows).", "",
             f"| Order | Hit@1 | Hit@{K_SHOWN} |", "|---|---|---|"]
    for name in ORDERS:
        r = results[name]
        lines.append(f"| {ORDER_LABELS[name]} | {_ci(r['hit1'])} | {_ci(r[f'hit{K_SHOWN}'])} |")
    gain = (results["shipped"]["hit1"]["rate"] - results["code"]["hit1"]["rate"]) * 100
    lines += ["", f"Gold occupation is the family's catch-all (`is_catchall`): {_ci(share)}.", "",
              "## Pre-registered verdict", "",
              f"Shipped Hit@1 minus code-order Hit@1: {gain:+.1f} points.", "",
              ("The within-family order is better than code order under the pre-registered rule."
               if verdict else
               "The rule is not met: the product keeps saying the order is not measured as a pick."),
              "This report changes no code or config.", ""]
    return "\n".join(lines)


def main() -> int:
    settings = get_settings()
    root = settings.data_root
    out = root / REPORT
    out.write_text("# Q4: order of occupations inside the right family, dev only\n\n" + PREREGISTERED,
                   encoding="utf-8")  # the rule is on disk before anything is computed
    e2_path = root / "eval" / "e2.jsonl"
    index_path = root / "data" / "raw" / "index2004.csv"
    occ_path = root / "data" / "processed" / "occupations.jsonl"
    for path in (e2_path, index_path, occ_path):
        if not path.exists():
            print(f"occupation_order: missing {path}", file=sys.stderr)
            return 1
    e2_dev = [r for r in read_jsonl(e2_path) if r.get("split") == "dev"]  # dev filter first
    occupations = sorted(read_jsonl(occ_path), key=lambda o: o["code"])
    try:
        rows = attach_codes(e2_dev, dev_rows_with_code(read_csv(index_path), occupations))
        single = single_occupation_rows(rows, occupations_by_2004(occupations))
        index = load_index(settings)
        m = measure(index, QueryVectors.load(root), single, occupations, settings, len(e2_dev))
    except (FileNotFoundError, ValueError, KeyError, MissingVectorError) as exc:
        print(f"occupation_order: {exc}", file=sys.stderr)
        return 1
    if not m.golds:
        print("occupation_order: no measured rows", file=sys.stderr)
        return 1
    results = {name: occupation_hits(m.orders[name], m.golds) for name in ORDERS}
    share = catchall_share(m.golds, {o["code"]: bool(o.get("is_catchall")) for o in occupations})
    verdict = better_than_code(results["shipped"], results["code"])
    out.write_text(render(m, results, share, verdict), encoding="utf-8")
    print(f"e2 dev {m.n_dev}, single-occupation {m.n_single}, measured {len(m.golds)}")
    for name in ORDERS:
        r = results[name]
        print(f"{name}: Hit@1 {_ci(r['hit1'])}  Hit@{K_SHOWN} {_ci(r[f'hit{K_SHOWN}'])}")
    print(f"catch-all share {_ci(share)}; better than code order: {verdict} -> {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
