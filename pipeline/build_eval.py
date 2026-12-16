"""Build eval/e2.jsonl (NCO-2004 index titles) and eval/e1.jsonl (Hindi family names) per PRD §8.1, §8.2, App. A.

E2: an index line is kept when its NCO-2004 code appears in the title table's `nco2004` column and every matching
2015 occupation is in one family (the gold family). It is dropped when its key equals the key of any 2015
occupation title in that family. Lines are then de-duplicated by key (first in index order kept) and split by
sha1(key): last hex digit 0-2 is dev, otherwise test.

E1 (only when data/processed/hindi_families.csv exists): one query per row whose code is in families.jsonl and whose
name contains Devanagari (§5.1); all test.
"""
from __future__ import annotations

import csv
import hashlib
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from app.search.normalize import detect_script
from app.settings import get_settings
from pipeline.build_records import read_jsonl, write_jsonl

NCO2004_RE = re.compile(r"^\d{4}\.\d{2}$")
DEV_DIGITS = frozenset("012")
DEVANAGARI = (0x0900, 0x097F)


def title_key(title: str) -> str:
    """§8.2: lower-case, punctuation removed, tokens sorted (same semantics as tests/test_leakage.py)."""
    text = "".join(ch for ch in unicodedata.normalize("NFC", title).lower()
                   if not unicodedata.category(ch).startswith("P"))
    return " ".join(sorted(text.split()))


def split_for(key: str) -> str:
    return "dev" if hashlib.sha1(key.encode("utf-8")).hexdigest()[-1] in DEV_DIGITS else "test"


def cell_codes(cell: str) -> list[str]:
    """A title-table cell holds zero, one or several `;`-separated NCO-2004 codes."""
    return [part.strip() for part in (cell or "").split(";") if NCO2004_RE.match(part.strip())]


def families_by_2004(occupations: list[dict]) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for occ in occupations:
        for code in cell_codes(occ.get("nco2004", "")):
            out.setdefault(code, set()).add(occ["family_code"])
    return out


def title_keys_by_family(occupations: list[dict]) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for occ in occupations:
        out.setdefault(occ["family_code"], set()).add(title_key(occ["title"]))
    return out


def build_e2(index_rows: list[dict[str, str]], occupations: list[dict]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Return (E2 rows, counts of every drop reason)."""
    by_code = families_by_2004(occupations)
    keys_2015 = title_keys_by_family(occupations)
    counts = {"lines": len(index_rows), "no_code": 0, "code_not_in_table": 0, "multi_family": 0,
              "empty_key": 0, "equals_2015_title": 0, "duplicate_key": 0}
    seen: set[str] = set()
    kept: list[tuple[str, str, str]] = []
    for line in index_rows:
        code = (line.get("nco2004") or "").strip()
        title = (line.get("title") or "").strip()
        if not NCO2004_RE.match(code):
            counts["no_code"] += 1
            continue
        families = by_code.get(code)
        if not families:
            counts["code_not_in_table"] += 1
            continue
        if len(families) > 1:
            counts["multi_family"] += 1
            continue
        family = next(iter(families))
        key = title_key(title)
        if not key:
            counts["empty_key"] += 1
            continue
        if key in keys_2015.get(family, set()):
            counts["equals_2015_title"] += 1
            continue
        if key in seen:
            counts["duplicate_key"] += 1
            continue
        seen.add(key)
        kept.append((title, family, key))
    rows = [{"id": f"e2-{i:05d}", "set": "e2", "split": split_for(key), "text": title,
             "script": detect_script(title), "gold_family": family}
            for i, (title, family, key) in enumerate(kept, start=1)]
    return rows, counts


def has_devanagari(text: str) -> bool:
    return any(DEVANAGARI[0] <= ord(ch) <= DEVANAGARI[1] for ch in text)


def build_e1(hindi_rows: list[dict[str, str]], family_codes: set[str]) -> list[dict[str, Any]]:
    kept = [(row["code"].strip(), row["name_hi"].strip()) for row in hindi_rows
            if (row.get("code") or "").strip() in family_codes and has_devanagari(row.get("name_hi") or "")]
    return [{"id": f"e1-{i:05d}", "set": "e1", "split": "test", "text": name, "script": detect_script(name),
             "gold_family": code}
            for i, (code, name) in enumerate(kept, start=1)]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def split_counts(rows: list[dict[str, Any]]) -> str:
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["split"]] = counts.get(row["split"], 0) + 1
    return ", ".join(f"{name} {counts[name]}" for name in sorted(counts)) or "none"


def main() -> int:
    root = get_settings().data_root
    index_path = root / "data" / "raw" / "index2004.csv"
    occupations_path = root / "data" / "processed" / "occupations.jsonl"
    families_path = root / "data" / "processed" / "families.jsonl"
    hindi_path = root / "data" / "processed" / "hindi_families.csv"
    for path in (index_path, occupations_path, families_path):
        if not path.exists():
            print(f"missing {path}", file=sys.stderr)
            return 1
    e2, counts = build_e2(read_csv(index_path), read_jsonl(occupations_path))
    write_jsonl(root / "eval" / "e2.jsonl", e2)
    print("e2 drops: " + ", ".join(f"{name} {value}" for name, value in counts.items()))
    print(f"e2 rows: {len(e2)} ({split_counts(e2)})")
    if not hindi_path.exists():
        print(f"e1 skipped: {hindi_path} not present")
        return 0
    family_codes = {fam["code"] for fam in read_jsonl(families_path)}
    e1 = build_e1(read_csv(hindi_path), family_codes)
    write_jsonl(root / "eval" / "e1.jsonl", e1)
    print(f"e1 rows: {len(e1)} ({split_counts(e1)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
