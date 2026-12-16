"""Load the e-Shram family list (NCO-codes5.pdf) and write its Hindi part to data/processed/hindi_families.csv (test T6).

Columns of the list: 4-digit code, family name, sector name. Names are kept exactly as extracted (surrounding
whitespace stripped, internal whitespace runs collapsed to one space). If the text is not real Unicode (T6 fails)
no CSV is written and the run exits non-zero: nothing is transliterated or repaired.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from app.settings import get_settings

PDF_NAME = "NCO-codes5.pdf"
SOURCE_URL = "https://register.eshram.gov.in/assets/file/NCO-codes5.pdf"
OUT_NAME = "hindi_families.csv"
FIELDS = ("code", "name_hi", "sector", "source")
T6_SHARE = 0.80
T6_MIN_DEVANAGARI = 3
T6_WORD = "खेत"
OTHER_CODE = "9999"

DEVANAGARI_RE = re.compile("[ऀ-ॿ]")
CODE_RE = re.compile(r"^\d{4}$")
CELL_SPLIT_RE = re.compile(r"\s*\|\s*|\t+|\s{2,}")
SPACE_RE = re.compile(r"\s+")

DROP_REASONS = ("non_numeric_code", "not_four_digits", "code_9999", "no_devanagari", "missing_cells")


@dataclass(frozen=True)
class Row:
    code: str
    name_hi: str
    sector: str

    @property
    def devanagari_count(self) -> int:
        return len(DEVANAGARI_RE.findall(self.name_hi))


def clean(text: str) -> str:
    return SPACE_RE.sub(" ", text).strip()


def split_cells(line: str) -> list[str]:
    return [clean(cell) for cell in CELL_SPLIT_RE.split(line.strip()) if clean(cell)]


def parse_row(line: str) -> tuple[Row | None, str | None]:
    """Parse one row (cells separated by ' | ', a tab or two or more spaces): (row, None) or (None, drop reason)."""
    cells = split_cells(line)
    if len(cells) < 2:
        return None, "missing_cells"
    code = cells[0]
    if not code.isdigit():
        return None, "non_numeric_code"
    if not CODE_RE.match(code):
        return None, "not_four_digits"
    if code == OTHER_CODE:
        return None, "code_9999"
    name = cells[1]
    if not DEVANAGARI_RE.search(name):
        return None, "no_devanagari"
    sector = cells[2] if len(cells) > 2 else ""
    return Row(code, name, sector), None


def t6_share(rows: list[Row]) -> float:
    if not rows:
        return 0.0
    return sum(1 for r in rows if r.devanagari_count >= T6_MIN_DEVANAGARI) / len(rows)


def extract(pdf_path: Path) -> tuple[list[str], str]:
    """Return candidate row lines (tables first; text lines for pages without tables) and the full extracted text."""
    import pdfplumber

    lines: list[str] = []
    texts: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            texts.append(text)
            tables = page.extract_tables()
            if tables:
                for table in tables:
                    for cells in table:
                        lines.append(" | ".join(clean(c) for c in cells if c and clean(c)))
            else:
                lines.extend(text.splitlines())
    return lines, "\n".join(texts)


def parse_lines(lines: list[str]) -> tuple[list[Row], dict[str, int], int]:
    """Hindi-part rows (any Devanagari in the name cell, 4-digit code, not 9999), drop counts, conflict count."""
    drops = {reason: 0 for reason in DROP_REASONS}
    first: dict[str, Row] = {}
    conflicts = 0
    for line in lines:
        row, reason = parse_row(line)
        if row is None:
            drops[reason or "missing_cells"] += 1
            continue
        if row.code in first:
            if first[row.code].name_hi != row.name_hi:
                conflicts += 1
            continue
        first[row.code] = row
    return [first[code] for code in sorted(first)], drops, conflicts


def write_csv(rows: list[Row], dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(FIELDS)
        for row in rows:
            writer.writerow([row.code, row.name_hi, row.sector, SOURCE_URL])


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_check(root: Path, result: dict) -> None:
    """The T6 outcome, committed so the README can cite it (reports/hindi_check.json)."""
    out = root / "reports" / "hindi_check.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    root = get_settings().data_root
    pdf_path = root / "data" / "raw" / PDF_NAME
    if not pdf_path.exists():
        print(f"missing {pdf_path}", file=sys.stderr)
        return 1
    lines, text = extract(pdf_path)
    rows, drops, conflicts = parse_lines(lines)
    share = t6_share(rows)
    has_word = T6_WORD in text
    devanagari_total = len(DEVANAGARI_RE.findall(text))
    print(f"T6: Hindi-part rows={len(rows)} share with >={T6_MIN_DEVANAGARI} Devanagari code points={share:.1%} "
          f"(need >= {T6_SHARE:.0%}); '{T6_WORD}' present={'yes' if has_word else 'no'}; "
          f"Devanagari code points in all text={devanagari_total}")
    print("dropped: " + ", ".join(f"{k}={v}" for k, v in drops.items()))
    print(f"conflicts (same code, different name; first kept)={conflicts}")
    passed = bool(rows) and share >= T6_SHARE and has_word
    write_check(root, {"source": SOURCE_URL, "pdf_sha256": sha256(pdf_path), "devanagari_code_points": devanagari_total,
                       "hindi_part_rows": len(rows), "t6_share": round(share, 4), "t6_word_present": has_word,
                       "t6_passed": passed})
    if not rows or share < T6_SHARE or not has_word:
        print("T6 FAILED: the Hindi text is not real Unicode; no CSV written (OQ2: E1 and the hi view are dropped)")
        return 1
    write_csv(rows, root / "data" / "processed" / OUT_NAME)
    print(f"wrote {len(rows)} rows to data/processed/{OUT_NAME}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
