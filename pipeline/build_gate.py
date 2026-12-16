"""Resolve eval/gate_draft.csv to eval/gate.jsonl (PRD App. A, App. E).

Keeps rows with confirmed = yes. A family title is matched exactly after trimming and case-folding. A title that
matches no family, or more than one family code, is listed and the script exits 1: a code is never guessed.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Any

from app.settings import get_settings
from pipeline.build_records import read_jsonl, write_jsonl

SCRIPT_BY_SUBSET = {"roman": "latin", "deva": "devanagari", "english": "latin"}


def fold(title: str) -> str:
    return " ".join(title.split()).casefold()


def read_draft(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return [row for row in csv.DictReader(fh) if (row.get("confirmed") or "").strip().casefold() == "yes"]


def titles_to_codes(families: list[dict]) -> dict[str, list[str]]:
    index: dict[str, list[str]] = {}
    for fam in families:
        index.setdefault(fold(fam["title"]), []).append(fam["code"])
    return index


def resolve(draft: list[dict[str, str]], families: list[dict]) -> tuple[list[dict[str, Any]], list[str]]:
    """Return (gate rows, problems). Problems name every unmatched, ambiguous or unknown-subset row."""
    index = titles_to_codes(families)
    rows: list[dict[str, Any]] = []
    problems: list[str] = []
    for item in draft:
        number = (item.get("n") or "").strip()
        title = item.get("expected_family_title") or ""
        subset = (item.get("subset") or "").strip()
        codes = index.get(fold(title), [])
        if not codes:
            problems.append(f"unmatched title (row {number}): {title!r}")
        elif len(codes) > 1:
            problems.append(f"ambiguous title (row {number}): {title!r} -> {', '.join(sorted(codes))}")
        if subset not in SCRIPT_BY_SUBSET:
            problems.append(f"unknown subset (row {number}): {subset!r}")
        if len(codes) == 1 and subset in SCRIPT_BY_SUBSET:
            rows.append({"id": f"gate-{int(number):02d}", "set": "gate", "split": "dev", "text": item["query"],
                         "script": SCRIPT_BY_SUBSET[subset], "gold_family": codes[0], "subset": subset})
    return rows, problems


def main() -> int:
    root = get_settings().data_root
    draft_path = root / "eval" / "gate_draft.csv"
    families_path = root / "data" / "processed" / "families.jsonl"
    for path in (draft_path, families_path):
        if not path.exists():
            print(f"missing {path}", file=sys.stderr)
            return 1
    rows, problems = resolve(read_draft(draft_path), read_jsonl(families_path))
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        print(f"gate: {len(problems)} problem(s); eval/gate.jsonl not written", file=sys.stderr)
        return 1
    rows.sort(key=lambda r: r["id"])
    write_jsonl(root / "eval" / "gate.jsonl", rows)
    print(f"gate rows kept: {len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
