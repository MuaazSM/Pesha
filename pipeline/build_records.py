"""Build occupation and family records from the title table (PRD §5.1, §5.3, App. A).

Reads data/raw/titles.csv (always), data/raw/descriptions.jsonl and data/processed/hindi_families.csv (optional).
Writes data/processed/occupations.jsonl, families.jsonl, families.csv and coverage.json.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from app.settings import get_settings

CODE_RE = re.compile(r"^\d{4}\.\d{4}$")
DEVANAGARI_RE = re.compile("[ऀ-ॿ]")
CATCHALL_NEC = "not elsewhere classified"
CATCHALL_OTHER_RE = re.compile(r",\s*other\s*$", re.IGNORECASE)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def is_catchall(title: str) -> bool:
    return CATCHALL_NEC in title.lower() or bool(CATCHALL_OTHER_RE.search(title))


def read_title_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))

    def order(row: dict[str, str]) -> int:
        try:
            return int(row["s_no"])
        except (KeyError, ValueError):
            return 10**9

    return sorted(rows, key=order)  # stable: file order breaks ties


def split_rows(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    """Return (kept rows: first per code, rows with a bad code, duplicate rows dropped)."""
    kept: dict[str, dict[str, str]] = {}
    bad: list[dict[str, str]] = []
    dropped: list[dict[str, str]] = []
    for row in rows:
        code = (row.get("nco2015") or "").strip()
        if not CODE_RE.match(code):
            bad.append(row)
        elif code in kept:
            dropped.append(row)
        else:
            kept[code] = row
    return [kept[c] for c in sorted(kept)], bad, dropped


def commonest(values: list[str]) -> str:
    """Most frequent value; a tie goes to the value seen first."""
    counts = Counter(values)
    best = max(counts.values())
    return next(v for v in values if counts[v] == best)


def read_descriptions(path: Path) -> tuple[dict[str, dict], dict[str, dict]]:
    occupations: dict[str, dict] = {}
    families: dict[str, dict] = {}
    if not path.exists():
        return occupations, families
    for entry in read_jsonl(path):
        target = families if entry.get("kind") == "family" else occupations
        target.setdefault(entry["code"], entry)
    return occupations, families


def read_hindi(path: Path) -> dict[str, str]:
    names: dict[str, str] = {}
    if not path.exists():
        return names
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            code, name = (row.get("code") or "").strip(), (row.get("name_hi") or "").strip()
            if name and DEVANAGARI_RE.search(name):
                names.setdefault(code, name)
    return names


def family_title(cells: list[str], published: str) -> str:
    """The table's family cell when all rows of the code agree. When they disagree (the table has a few
    shifted cells, e.g. 7222 and 8112), use the family title published in Volume II if parsed, else the
    commonest cell."""
    if len(set(cells)) == 1:
        return cells[0]
    return published or commonest(cells)


def build_occupations(rows: list[dict[str, str]], descriptions: dict[str, dict],
                      family_descriptions: dict[str, dict] | None = None) -> list[dict[str, Any]]:
    """`rows` are the kept rows. Group titles are the commonest cell among the rows sharing the code;
    family titles follow `family_title`."""
    family_descriptions = family_descriptions or {}
    family_cells: dict[str, list[str]] = {}
    group_cells: dict[str, list[str]] = {}
    for row in rows:
        code = row["nco2015"].strip()
        family_cells.setdefault(code[:4], []).append(row["family"].strip())
        group_cells.setdefault(code[:3], []).append(row["group"].strip())
    out = []
    for row in rows:
        code = row["nco2015"].strip()
        title = row["title"].strip()
        entry = descriptions.get(code, {})
        out.append({
            "code": code,
            "title": title,
            "nco2004": (row.get("nco2004") or "").strip(),
            "division_code": code[:1],
            "division_title": row["division"].strip(),
            "group_code": code[:3],
            "group_title": commonest(group_cells[code[:3]]),
            "family_code": code[:4],
            "family_title": family_title(family_cells[code[:4]],
                                         (family_descriptions.get(code[:4]) or {}).get("title", "").strip()),
            "description": entry.get("description") or "",
            "qp": entry.get("qp") or [],
            "is_catchall": is_catchall(title),
        })
    return out


def build_families(occupations: list[dict], descriptions: dict[str, dict], hindi: dict[str, str]) -> list[dict[str, Any]]:
    by_family: dict[str, list[dict]] = {}
    for occ in occupations:
        by_family.setdefault(occ["family_code"], []).append(occ)
    out = []
    for code in sorted(by_family):
        first = by_family[code][0]
        out.append({
            "code": code,
            "title": first["family_title"],
            "description": (descriptions.get(code) or {}).get("description") or "",
            "division_code": first["division_code"],
            "division_title": first["division_title"],
            "title_hi": hindi.get(code, ""),
            "n_occupations": len(by_family[code]),
        })
    return out


def write_families_csv(path: Path, families: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["code", "title", "division_title"])
        for fam in families:
            writer.writerow([fam["code"], fam["title"], fam["division_title"]])


def build(raw_dir: Path, processed_dir: Path) -> dict[str, Any]:
    rows = read_title_rows(raw_dir / "titles.csv")
    kept, bad, dropped = split_rows(rows)
    occ_desc, fam_desc = read_descriptions(raw_dir / "descriptions.jsonl")
    hindi = read_hindi(processed_dir / "hindi_families.csv")
    occupations = build_occupations(kept, occ_desc, fam_desc)
    families = build_families(occupations, fam_desc, hindi)
    codes = {o["code"] for o in occupations}
    family_codes = {f["code"] for f in families}
    coverage = {
        "rows": len(rows),
        "rows_bad_code": len(bad),
        "duplicate_rows_dropped": len(dropped),
        "occupations": len(occupations),
        "with_description": sum(1 for o in occupations if o["description"]),
        "with_qp": sum(1 for o in occupations if o["qp"]),
        "families": len(families),
        "families_with_description": sum(1 for f in families if f["description"]),
        "with_hindi_name": sum(1 for f in families if f["title_hi"]),
        "descriptions_dropped_not_in_table": sum(1 for c in occ_desc if c not in codes),
        "family_descriptions_dropped_not_in_table": sum(1 for c in fam_desc if c not in family_codes),
        "hindi_names_dropped_not_in_table": sum(1 for c in hindi if c not in family_codes),
    }
    processed_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(processed_dir / "occupations.jsonl", occupations)
    write_jsonl(processed_dir / "families.jsonl", families)
    write_families_csv(processed_dir / "families.csv", families)
    (processed_dir / "coverage.json").write_text(
        json.dumps(coverage, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report(bad, dropped, coverage)
    return coverage


def report(bad: list[dict[str, str]], dropped: list[dict[str, str]], coverage: dict[str, Any]) -> None:
    for row in bad:
        print(f"bad code: S.No. {row.get('s_no')} {row.get('nco2015')!r} {row.get('title')!r}")
    for row in dropped:
        print(f"duplicate code dropped: S.No. {row.get('s_no')} {row.get('nco2015')} {row.get('title')!r}")
    for key, value in coverage.items():
        print(f"{key}: {value}")


def main() -> int:
    root = get_settings().data_root
    raw = root / "data" / "raw"
    if not (raw / "titles.csv").exists():
        print(f"missing {raw / 'titles.csv'}", file=sys.stderr)
        return 1
    build(raw, root / "data" / "processed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
