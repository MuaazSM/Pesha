"""Parse the e-Shram occupation code list (data/raw/NCO-codes5.pdf) to data/processed/eshram.jsonl.

The list is a 15-page table: S.No | Occupation Code | NCO family name | sector | Job Role/Occupation. The printed
headers of the third and fourth columns read "Sector Name" and "Family Name", but the third column holds NCO-2015
family titles ("Field Crop and Vegetable Growers") and the fourth the e-Shram sectors ("Agriculture",
"Capital Goods & Manufacturing"); the fields are named for what the columns hold.

Words are placed in columns by their x position against the table's vertical rules (the same on every page). A line
whose S.No column holds a number starts a row; every other line continues the row above it (cells are top-aligned;
`check_bands` verifies this against the horizontal rules). Wrapped cell lines are joined with one space; the text is
otherwise kept exactly as extracted. No model is involved: this is a table parse.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Iterable, NamedTuple

from app.settings import get_settings

PDF_NAME = "NCO-codes5.pdf"
SOURCE_URL = "https://register.eshram.gov.in/assets/file/NCO-codes5.pdf"
OUT_NAME = "eshram.jsonl"
REPORT_NAME = "eshram_parse.json"
MIN_ROWS = 50

# Vertical rules of the table (x, points), identical on all 15 pages: S.No | code | family | sector | job role.
COLUMN_RULES = (72.0, 162.0, 333.0, 428.0)
COLUMNS = ("sno", "code", "family_name", "sector", "job_role")
LINE_TOLERANCE = 2.0  # words whose tops differ by less than this are on one line
HEADER_WORD = "S.No"


class Word(NamedTuple):
    page: int
    top: float
    x0: float
    text: str


class Line(NamedTuple):
    page: int
    top: float
    cells: tuple[str, ...]  # one string per column, "" when empty


def column_of(x0: float) -> int:
    return sum(1 for rule in COLUMN_RULES if x0 >= rule)


def group_lines(words: Iterable[Word]) -> list[Line]:
    """Words to lines (same page, tops within LINE_TOLERANCE), each split into the five columns by x position."""
    ordered = sorted(words, key=lambda w: (w.page, w.top, w.x0))
    groups: list[list[Word]] = []
    for word in ordered:
        if groups and groups[-1][0].page == word.page and abs(word.top - groups[-1][0].top) < LINE_TOLERANCE:
            groups[-1].append(word)
        else:
            groups.append([word])
    lines = []
    for group in groups:
        cells: list[list[str]] = [[] for _ in COLUMNS]
        for word in sorted(group, key=lambda w: w.x0):
            cells[column_of(word.x0)].append(word.text)
        lines.append(Line(group[0].page, group[0].top, tuple(" ".join(c) for c in cells)))
    return lines


def is_header(line: Line) -> bool:
    return line.cells[0] == HEADER_WORD


def merge_rows(lines: Iterable[Line]) -> tuple[list[dict], list[Line]]:
    """Rows (continuation lines joined to the cells above with one space) and lines that precede any row."""
    rows: list[dict] = []
    orphans: list[Line] = []
    for line in lines:
        if is_header(line):
            continue
        if line.cells[0].isdigit():
            rows.append({"sno": int(line.cells[0]), "page": line.page, "tops": [line.top],
                         **{name: text for name, text in zip(COLUMNS[1:], line.cells[1:])}})
            continue
        if not rows:
            orphans.append(line)
            continue
        row = rows[-1]
        row["tops"].append(line.top)
        if line.cells[0]:
            orphans.append(line)  # text in the S.No column that is not a number: never silently merged
        for name, text in zip(COLUMNS[1:], line.cells[1:]):
            if text:
                row[name] = f"{row[name]} {text}" if row[name] else text
    return rows, orphans


def sno_gaps(snos: list[int]) -> list[int]:
    present = set(snos)
    return [n for n in range(1, max(present) + 1) if n not in present] if present else []


def duplicates(values: list[str]) -> list[str]:
    seen: set[str] = set()
    dups: set[str] = set()
    for value in values:
        (dups if value in seen else seen).add(value)
    return sorted(dups)


def check_bands(rows: list[dict], bands: dict[int, list[float]]) -> list[int]:
    """S.No of rows whose lines span a horizontal rule of the S.No column (a continuation joined to the wrong row)."""
    bad = []
    for row in rows:
        rules = bands.get(row["page"], [])
        first, last = min(row["tops"]), max(row["tops"])
        if any(first < rule < last for rule in rules):
            bad.append(row["sno"])
    return bad


def extract(pdf_path: Path) -> tuple[list[Word], dict[int, list[float]]]:
    """All words (page, top, x0, text) and, per page, the y of the horizontal rules across the S.No column."""
    import pdfplumber

    words: list[Word] = []
    bands: dict[int, list[float]] = {}
    with pdfplumber.open(pdf_path) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            words.extend(Word(number, float(w["top"]), float(w["x0"]), w["text"]) for w in page.extract_words())
            bands[number] = sorted({round(float(e["top"]), 1) for e in page.edges
                                    if e["orientation"] == "h" and e["x0"] < COLUMN_RULES[0] - 10
                                    and e["x1"] >= COLUMN_RULES[0] - 1})
    return words, bands


def public_row(row: dict) -> dict:
    return {"code": row["code"], "sno": row["sno"], "sector": row["sector"],
            "family_name": row["family_name"], "job_role": row["job_role"]}


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in sorted(rows, key=lambda r: (r["code"], r["sno"])):
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def occupation_codes(root: Path) -> set[str]:
    path = root / "data" / "processed" / "occupations.jsonl"
    with path.open(encoding="utf-8") as fh:
        return {json.loads(line)["code"] for line in fh if line.strip()}


def main() -> int:
    root = get_settings().data_root
    pdf_path = root / "data" / "raw" / PDF_NAME
    if not pdf_path.exists():
        print(f"missing {pdf_path}", file=sys.stderr)
        return 1
    words, bands = extract(pdf_path)
    rows, orphans = merge_rows(group_lines(words))
    rows = sorted(rows, key=lambda r: r["sno"])
    gaps = sno_gaps([r["sno"] for r in rows])
    dup_snos = duplicates([str(r["sno"]) for r in rows])
    split_rows = check_bands(rows, bands)
    empty = [r["sno"] for r in rows if not all(r[name] for name in COLUMNS[1:])]
    out = [public_row(r) for r in rows]
    codes = [r["code"] for r in out]
    known = occupation_codes(root)
    not_found = sorted({c for c in codes if c not in known})
    report = {
        "source": SOURCE_URL,
        "pdf_sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
        "rows_parsed": len(out),
        "rows_code_in_occupations": sum(1 for c in codes if c in known),
        "rows_not_found": sum(1 for c in codes if c not in known),
        "codes_not_found": not_found,
        "distinct_codes": len(set(codes)),
        "families_total": len({k.split(".")[0] for k in known}),
        "families_with_eshram_occupation": len({c.split(".")[0] for c in codes if c in known}),
        "duplicate_codes": duplicates(codes),
        "sno_gaps": gaps,
        "duplicate_snos": [int(s) for s in dup_snos],
        "rows_spanning_a_rule": split_rows,
        "rows_with_empty_cell": empty,
        "unplaced_lines": [" | ".join(line.cells) for line in orphans],
    }
    (root / "reports").mkdir(parents=True, exist_ok=True)
    (root / "reports" / REPORT_NAME).write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"rows parsed={len(out)} distinct codes={report['distinct_codes']} "
          f"in occupations.jsonl={report['rows_code_in_occupations']} not found={report['rows_not_found']} "
          f"duplicate codes={len(report['duplicate_codes'])}")
    print(f"S.No gaps={gaps} duplicate S.No={report['duplicate_snos']} rows spanning a rule={split_rows} "
          f"rows with an empty cell={empty} unplaced lines={len(orphans)}")
    failures = []
    if len(out) < MIN_ROWS:
        failures.append(f"only {len(out)} rows (need >= {MIN_ROWS})")
    # A gap with no unplaced text is the source's own numbering (the 17 Dec PDF skips S.No 380); it is reported,
    # not fatal. Repeated numbers, or text that could not be placed, are fatal.
    if dup_snos:
        failures.append("S.No sequence has repeats")
    if split_rows or orphans:
        failures.append("continuation lines could not be placed with certainty")
    if failures:
        print("FAILED: " + "; ".join(failures), file=sys.stderr)
        return 1
    write_jsonl(root / "data" / "processed" / OUT_NAME, out)
    print(f"wrote {len(out)} rows to data/processed/{OUT_NAME}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
