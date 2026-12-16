"""Parse the NCO-2004 alphabetical index (data/raw/AlphabeticalIndex.pdf) to data/raw/index2004.csv.

Each entry is a title, an NCO-2004 code (`dddd.dd`) and an NCO-1968 code. A line with no NCO-2004 code that is not
a header, a section letter or a page number is the wrapped remainder of the previous entry's title and is joined to
it. Titles are kept as published. Columns: `title,nco2004,nco1968`.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

from app.settings import get_settings

ENTRY_RE = re.compile(r"^(?P<title>.*?\S)\s+(?P<nco2004>\d{4}\.\d{2})(?:\s+(?P<nco1968>\S+))?\s*$")
SECTION_LETTER_RE = re.compile(r"^[A-Z]$")
PAGE_NUMBER_RE = re.compile(r"^[-–\s]*\d+[-–\s]*$")
HEADER_RE = re.compile(r"alphabetical\s+index|\bnco\b|occupational\s+title|^title\b|^code\b", re.IGNORECASE)
_WHITESPACE = re.compile(r"\s+")

Row = dict[str, str]


def collapse(text: str) -> str:
    return _WHITESPACE.sub(" ", text).strip()


def is_skipped(line: str) -> bool:
    """Headers, single section letters and page numbers carry no entry text."""
    return (not line or bool(SECTION_LETTER_RE.match(line)) or bool(PAGE_NUMBER_RE.match(line))
            or bool(HEADER_RE.search(line)))


def join_title(head: str, tail: str) -> str:
    if head.endswith("-") and tail[:1].islower():
        return head[:-1] + tail
    return f"{head} {tail}"


def parse_lines(lines: list[str]) -> list[Row]:
    rows: list[Row] = []
    for raw in lines:
        line = collapse(raw)
        match = ENTRY_RE.match(line)
        if match:
            rows.append({"title": collapse(match["title"]), "nco2004": match["nco2004"],
                         "nco1968": match["nco1968"] or ""})
        elif not is_skipped(line) and rows:
            rows[-1]["title"] = join_title(rows[-1]["title"], line)
    return rows


# Each page has two columns of entries. Read the left column, then the right, so that a line never mixes the
# two. The gutter lies between x = 295 (end of the left column's NCO-1968 codes) and x = 307 on every page.
COLUMN_SPLIT_X = 300.0


def extract_lines(path: Path) -> list[str]:
    import pdfplumber

    lines: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            split = min(COLUMN_SPLIT_X, float(page.width))
            for bbox in ((0, 0, split, page.height), (split, 0, page.width, page.height)):
                lines.extend((page.crop(bbox).extract_text() or "").splitlines())
    return lines


def has_digit(title: str) -> bool:
    """No occupational title in the index contains a digit; one that does has absorbed a code and the next entry."""
    return any(ch.isdigit() for ch in title)


def write_csv(path: Path, rows: list[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["title", "nco2004", "nco1968"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    root = get_settings().data_root
    pdf_path = root / "data" / "raw" / "AlphabeticalIndex.pdf"
    if not pdf_path.exists():
        print(f"missing {pdf_path}: save the NCO-2004 alphabetical index PDF there first", file=sys.stderr)
        return 1
    parsed = parse_lines(extract_lines(pdf_path))
    rows = [r for r in parsed if not has_digit(r["title"])]
    if not rows:
        print(f"no index entries parsed from {pdf_path}", file=sys.stderr)
        return 1
    write_csv(root / "data" / "raw" / "index2004.csv", rows)
    stats = {"pdf_sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(), "entries_parsed": len(parsed),
             "dropped_title_with_digit": len(parsed) - len(rows), "entries_kept": len(rows)}
    out = root / "reports" / "index2004_parse.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(stats, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"index2004 rows: {len(rows)} (dropped {len(parsed) - len(rows)} whose title contains a digit: "
          "codes printed with stray spaces were not recognised there, so two entries ran together)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
