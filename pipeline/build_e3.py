"""Build eval/e3.jsonl from blind labels (PRD §8.1, §8.2, App. A).

Inputs in eval/: e3_raw.csv (id,person,text), e3_labels_a.csv and e3_labels_b.csv (id,family_code), optional
e3_resolved.csv (id,family_code, where family_code may be `drop`). A row is kept when both labels agree, or when a
disagreement has a resolved code. Unresolved disagreements go to eval/e3_disagreements.csv.

Refuses to run if eval/query_meta.jsonl already holds any `e3` row: labels must exist before any E3 text touches the
model. Also refuses if a gold code is not a family in data/processed/families.jsonl.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

from app.search.normalize import detect_script
from app.settings import get_settings
from pipeline.build_records import read_jsonl, write_jsonl

DROP = "drop"
DISAGREEMENT_FIELDS = ["id", "person", "text", "label_a", "label_b"]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def labels(rows: list[dict[str, str]]) -> dict[str, str]:
    return {(r.get("id") or "").strip(): (r.get("family_code") or "").strip() for r in rows}


def e3_already_embedded(query_meta: Path) -> bool:
    if not query_meta.exists():
        return False
    with query_meta.open(encoding="utf-8") as fh:
        return any(json.loads(line).get("set") == "e3" for line in fh if line.strip())


def build_e3(raw: list[dict[str, str]], labels_a: dict[str, str], labels_b: dict[str, str],
             resolved: dict[str, str]) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, int]]:
    """Return (e3 rows, unresolved disagreements, counts)."""
    rows: list[dict[str, Any]] = []
    unresolved: list[dict[str, str]] = []
    counts = {"n_raw": len(raw), "agreed": 0, "resolved": 0, "dropped": 0, "unresolved": 0}
    for item in raw:
        rid = (item.get("id") or "").strip()
        a, b = labels_a.get(rid, ""), labels_b.get(rid, "")
        if a and a == b:
            counts["agreed"] += 1
            gold = a
        elif resolved.get(rid, "").casefold() == DROP:
            counts["dropped"] += 1
            continue
        elif resolved.get(rid):
            counts["resolved"] += 1
            gold = resolved[rid]
        else:
            counts["unresolved"] += 1
            unresolved.append({"id": rid, "person": item.get("person", ""), "text": item.get("text", ""),
                               "label_a": a, "label_b": b})
            continue
        text = item.get("text", "")
        rows.append({"id": rid, "set": "e3", "split": "test", "text": text, "script": detect_script(text),
                     "gold_family": gold, "person": (item.get("person") or "").strip(),
                     "label_a": a, "label_b": b})
    rows.sort(key=lambda r: r["id"])
    unresolved.sort(key=lambda r: r["id"])
    return rows, unresolved, counts


def write_disagreements(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=DISAGREEMENT_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    root = get_settings().data_root
    eval_dir = root / "eval"
    if e3_already_embedded(eval_dir / "query_meta.jsonl"):
        print("refused: eval/query_meta.jsonl already holds e3 rows; labels must exist before any E3 text "
              "touches the model (§8.2)", file=sys.stderr)
        return 1
    paths = [eval_dir / "e3_raw.csv", eval_dir / "e3_labels_a.csv", eval_dir / "e3_labels_b.csv",
             root / "data" / "processed" / "families.jsonl"]
    for path in paths:
        if not path.exists():
            print(f"missing {path}", file=sys.stderr)
            return 1
    resolved_path = eval_dir / "e3_resolved.csv"
    resolved = labels(read_csv(resolved_path)) if resolved_path.exists() else {}
    rows, unresolved, counts = build_e3(read_csv(paths[0]), labels(read_csv(paths[1])),
                                        labels(read_csv(paths[2])), resolved)
    family_codes = {fam["code"] for fam in read_jsonl(paths[3])}
    unknown = sorted({r["gold_family"] for r in rows} - family_codes)
    if unknown:
        print(f"refused: gold codes not in families.jsonl: {', '.join(unknown)}", file=sys.stderr)
        return 1
    write_jsonl(eval_dir / "e3.jsonl", rows)
    write_disagreements(eval_dir / "e3_disagreements.csv", unresolved)
    rate = counts["agreed"] / counts["n_raw"] if counts["n_raw"] else 0.0
    print(f"e3 n: {len(rows)} (agreed {counts['agreed']}, resolved {counts['resolved']})")
    print(f"e3 agreement rate: {rate:.3f} ({counts['agreed']}/{counts['n_raw']})")
    print(f"e3 dropped: {counts['dropped']}; unresolved: {counts['unresolved']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
