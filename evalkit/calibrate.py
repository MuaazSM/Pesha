"""T_low (§6.4): 5th percentile of the best dense score over dev queries whose gold family is in the
dense top 5, on the shipped index. Dev = the gate queries plus the E2 dev split. Stored vectors only.

Run: python -m evalkit.calibrate  (writes config/thresholds.json)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from app.search.fuse import t_low_from_dev
from app.settings import Settings, get_settings
from evalkit.systems import EvalIndex, MissingVectorError, QueryVectors, load_index, read_jsonl, run_set


def dev_queries(root: Path) -> list[dict]:
    rows: list[dict] = []
    gate = root / "eval" / "gate.jsonl"
    if gate.exists():
        rows += read_jsonl(gate)
    e2 = root / "eval" / "e2.jsonl"
    if e2.exists():
        rows += [r for r in read_jsonl(e2) if r.get("split") == "dev"]
    return rows


def calibrate(settings: Settings, index: EvalIndex, qvecs: QueryVectors) -> dict:
    queries = dev_queries(settings.data_root)
    if not queries:
        raise ValueError("no dev queries (eval/gate.jsonl, eval/e2.jsonl dev split)")
    results = run_set(index, qvecs, queries, settings)
    best = [r.best_dense for r in results if r.gold in r.ranked["dense"][:5]]
    if not best:
        raise ValueError(f"none of {len(results)} dev queries has its gold family in the dense top 5")
    return {"calibrated": True, "T_low": t_low_from_dev(best), "n_dev": len(best), "_n_queries": len(results)}


def write_thresholds(root: Path, result: dict) -> Path:
    path = root / "config" / "thresholds.json"
    out = {"calibrated": result["calibrated"], "T_low": result["T_low"], "n_dev": result["n_dev"]}
    path.write_text(json.dumps(out) + "\n", encoding="utf-8")
    return path


def main() -> int:
    settings = get_settings()
    try:
        index = load_index(settings)
        result = calibrate(settings, index, QueryVectors.load(settings.data_root))
    except (FileNotFoundError, ValueError, MissingVectorError) as exc:
        print(f"calibrate: {exc}", file=sys.stderr)
        return 1
    path = write_thresholds(settings.data_root, result)
    print(f"dev queries {result['_n_queries']}, gold in dense top 5 {result['n_dev']}, "
          f"T_low {result['T_low']:.4f} -> {path.relative_to(settings.data_root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
