"""Parse NCO-2015 Volume II-A and II-B into data/raw/descriptions.jsonl (test T4).

Text is extracted with pdfplumber page by page. Descriptions are kept as published: no rewording, no spelling
fixes. Each output line is {"kind": "occupation"|"family", "code", "title", "description", "qp"}.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

from app.settings import get_settings

VOLUMES = (
    "National_Classification_of_Occupations_Vol_II-A-2015.pdf",
    "National_Classification_of_Occupations_Vol_II-B-2015.pdf",
)
CHECK_PAGES = range(29, 35)  # pages 30-35 of Volume II-A, 0-based
T4_PASS = 0.90

CODE_RE = re.compile(r"^\d{4}\.\d{4}$")
FAMILY_RE = re.compile(r"^Family (\d{4})$")
GROUP_RE = re.compile(r"^Group \d{3}$")
SUB_DIVISION_RE = re.compile(r"^Sub Division \d{2}$")
DIVISION_RE = re.compile(r"^Divisi?on(\s+\d)?$")  # the division heading; its number prints on its own line
HEADER_RE = re.compile(r"^National Classification of Occupations\s*[–-]\s*2015\s+Divis?i?s?on\s+\d$")
VOLUME_RE = re.compile(r"^VOLUME II ?[AB]$")
VOLUME_WITH_PAGE_RE = re.compile(r"^VOLUME II ?[AB]\s+\d{1,4}$")  # the footer prints the page number on the same line
PAGE_NUMBER_RE = re.compile(r"^\d{1,4}$")
QP_MARK_RE = re.compile(r"^Qualification Pack Details:?$")
# The ISCO marker can lose its inner space ("ISCO 08Unit Group") or wrap before "Details:".
ISCO_MARK_RE = re.compile(r"^ISCO 08\s*Unit Group(\s*Details:?)?$")
GLUED_CODE_RE = re.compile(r"(?<=[A-Za-z])\d{4}\.\d{4}$")  # a code line the extractor joined to the line before
MARKER_RE = re.compile(r"Qualification Pack Details|ISCO 08\s*Unit Group")
QP_KEYS = (
    ("QP NOS Reference", "qp_nos_reference"),
    ("QP NOS Name", "qp_nos_name"),
    ("NSQF Level", "nsqf_level"),
)
HYPHEN_END_RE = re.compile(r"\w-$")
WORD_START_RE = re.compile(r"^\w")


# ---------------------------------------------------------------- text level (no pdfplumber below this line)


def is_noise(line: str) -> bool:
    """Running header, 'VOLUME II A/B' footer, or a line that is only a page number."""
    return bool(
        HEADER_RE.match(line) or VOLUME_RE.match(line) or VOLUME_WITH_PAGE_RE.match(line) or PAGE_NUMBER_RE.match(line)
    )


def split_line(line: str) -> list[str]:
    """A block marker printed on the same line as body text starts its own line; so does a code line that the
    extractor joined to the end of the line before it."""
    found = MARKER_RE.search(line, 1)
    if found:
        return split_line(line[: found.start()].rstrip()) + split_line(line[found.start():])
    glued = GLUED_CODE_RE.search(line)
    if glued:
        return [line[: glued.start()], glued.group(0)]
    return [line]


def clean_lines(text: str) -> list[str]:
    """Strip lines, drop empty lines, headers and page numbers; put block markers on their own line."""
    out: list[str] = []
    for raw in text.splitlines():
        line = " ".join(raw.split())
        if line and not is_noise(line):
            out.extend(part for part in split_line(line) if part)
    return out


def join_lines(lines: list[str]) -> str:
    """Join lines with a space; a word split by a hyphen at a line end is joined with its hyphen kept.

    In Volume II the hyphen at a line end is part of the published word (co-ordinate, X-ray), so it stays."""
    text = ""
    for line in lines:
        if text and HYPHEN_END_RE.search(text) and WORD_START_RE.match(line):
            text += line
        elif text:
            text += " " + line
        else:
            text = line
    return " ".join(text.split())


def is_heading(line: str) -> bool:
    return bool(
        CODE_RE.match(line) or FAMILY_RE.match(line) or GROUP_RE.match(line) or SUB_DIVISION_RE.match(line)
        or DIVISION_RE.match(line)
    )


def is_occupation_stop(line: str) -> bool:
    return bool(QP_MARK_RE.match(line) or ISCO_MARK_RE.match(line) or is_heading(line))


def match_qp_key(line: str) -> tuple[str, str] | None:
    for label, key in QP_KEYS:
        if line == label or line.startswith(label + " "):
            return key, line[len(label):].strip()
    return None


def parse_qp_block(lines: list[str]) -> list[dict[str, str]]:
    """Values after QP NOS Reference, QP NOS Name, NSQF Level; a value may wrap; blank values are skipped."""
    items: list[dict[str, list[str]]] = []
    current_key: str | None = None
    for line in lines:
        found = match_qp_key(line)
        if found:
            key, value = found
            if not items or key in items[-1]:
                items.append({})
            items[-1][key] = [value] if value else []
            current_key = key
        elif current_key is not None and items:
            items[-1][current_key].append(line)
    packs: list[dict[str, str]] = []
    for item in items:
        pack = {key: join_lines(parts) for key, parts in item.items() if join_lines(parts)}
        if pack:
            packs.append(pack)
    return packs


def take_until(lines: list[str], start: int, stop) -> tuple[list[str], int]:
    end = start
    while end < len(lines) and not stop(lines[end]):
        end += 1
    return lines[start:end], end


def parse_occupation(lines: list[str], i: int) -> tuple[dict, int]:
    code = lines[i]
    title = lines[i + 1] if i + 1 < len(lines) and not is_occupation_stop(lines[i + 1]) else ""
    body, j = take_until(lines, i + 2 if title else i + 1, is_occupation_stop)
    packs: list[dict[str, str]] = []
    while j < len(lines) and (QP_MARK_RE.match(lines[j]) or ISCO_MARK_RE.match(lines[j])):
        if QP_MARK_RE.match(lines[j]):
            block, j = take_until(lines, j + 1, is_occupation_stop)
            packs.extend(parse_qp_block(block))
        else:
            _, j = take_until(lines, j + 1, lambda s: is_occupation_stop(s) and not ISCO_MARK_RE.match(s))
    record = {"kind": "occupation", "code": code, "title": title, "description": join_lines(body), "qp": packs}
    return record, j


def parse_family(lines: list[str], i: int) -> tuple[dict, int]:
    code = FAMILY_RE.match(lines[i]).group(1)
    title = lines[i + 1] if i + 1 < len(lines) and not is_heading(lines[i + 1]) else ""
    body, j = take_until(lines, i + 2 if title else i + 1, is_heading)
    return {"kind": "family", "code": code, "title": title, "description": join_lines(body), "qp": []}, j


def parse_text(text: str) -> list[dict]:
    """Parse cleaned Volume II text (one column, reading order) into occupation and family records."""
    lines = clean_lines(text)
    records: list[dict] = []
    i = 0
    while i < len(lines):
        if CODE_RE.match(lines[i]):
            record, i = parse_occupation(lines, i)
            records.append(record)
        elif FAMILY_RE.match(lines[i]):
            record, i = parse_family(lines, i)
            records.append(record)
        else:
            i += 1
    return records


def dedupe(records: list[dict]) -> tuple[list[dict], int]:
    """Keep the first record per (kind, code); return the records sorted by code and the number dropped."""
    seen: dict[tuple[str, str], dict] = {}
    for record in records:
        seen.setdefault((record["kind"], record["code"]), record)
    kept = sorted(seen.values(), key=lambda r: (r["code"], r["kind"]))
    return kept, len(records) - len(kept)


# ---------------------------------------------------------------- PDF level

Line = tuple[str, bool]  # (text, printed in bold)


def _line_item(line: dict) -> Line:
    chars = [c for c in line.get("chars", []) if c["text"].strip()]
    bold = bool(chars) and all("Bold" in c["fontname"] for c in chars)
    return line["text"].strip(), bold


def merge_title_lines(items: list[Line]) -> list[str]:
    """A bold title may wrap, also across a column or page break; join the bold lines after a code or
    'Family NNNN' line into one title line. Header and footer lines in between are kept for clean_lines."""
    out: list[str] = []
    i = 0
    while i < len(items):
        text = items[i][0]
        out.append(text)
        i += 1
        tail = split_line(" ".join(text.split()))[-1]
        if not (CODE_RE.match(tail) or FAMILY_RE.match(tail)):
            continue
        noise: list[str] = []
        parts: list[str] = []
        while i < len(items):
            line, bold = items[i]
            if is_noise(" ".join(line.split())) and not parts:
                noise.append(line)
            elif bold and not is_occupation_stop(line) and not DIVISION_RE.match(line):
                parts.append(line)
            else:
                break
            i += 1
        out.extend(noise)
        if parts:
            out.append(join_lines(parts))
    return out


def page_items_full(page) -> list[Line]:
    return [_line_item(line) for line in page.extract_text_lines(return_chars=True)]


def page_items_crop(page) -> list[Line]:
    """Header and footer from the full width; the body cropped at the horizontal midpoint, left then right."""
    full = page.extract_text_lines(return_chars=False)
    top, bottom = 0.0, float(page.height)
    head: list[Line] = []
    foot: list[Line] = []
    if full and HEADER_RE.match(" ".join(full[0]["text"].split())):
        head.append((full[0]["text"], False))
        top = float(full[0]["bottom"]) + 0.5
    last = " ".join(full[-1]["text"].split()) if full else ""
    if len(full) > 1 and (VOLUME_RE.match(last) or VOLUME_WITH_PAGE_RE.match(last)):
        foot.append((full[-1]["text"], False))
        bottom = float(full[-1]["top"]) - 0.5
    mid = float(page.width) / 2
    body: list[Line] = []
    for box in ((0.0, top, mid, bottom), (mid, top, float(page.width), bottom)):
        body.extend(_line_item(line) for line in page.crop(box).extract_text_lines(return_chars=True))
    return head + body + foot


def count_codes(lines: list[str]) -> int:
    return sum(1 for line in lines if CODE_RE.match(line.strip()))


def choose_mode(pdf) -> str:
    """T4 reading-order check on pages 30-35 of Volume II-A: crop if code lines are fewer than one per page or
    if full-width lines merge code lines with the other column's text (cropping then finds more code lines)."""
    pages = [pdf.pages[i] for i in CHECK_PAGES if i < len(pdf.pages)]
    full = sum(count_codes((page.extract_text() or "").splitlines()) for page in pages)
    crop = sum(count_codes([text for text, _ in page_items_crop(page)]) for page in pages)
    print(f"reading-order check, pages 30-35 of II-A: code lines full-width {full}, cropped {crop}")
    if full < len(pages) or crop > full:
        return "crop"
    return "full"


def extract_volume(path: Path, mode: str) -> str:
    """Text of one volume in reading order, with wrapped titles joined onto one line."""
    import pdfplumber

    items: list[Line] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            items.extend(page_items_crop(page) if mode == "crop" else page_items_full(page))
            page.flush_cache()
    return "\n".join(merge_title_lines(items))


def table_codes(path: Path) -> set[str]:
    with path.open(encoding="utf-8", newline="") as handle:
        return {row["nco2015"] for row in csv.DictReader(handle) if CODE_RE.match(row["nco2015"])}


def write_jsonl(path: Path, records: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> int:
    import pdfplumber

    raw_dir = get_settings().data_root / "data" / "raw"
    paths = [raw_dir / name for name in VOLUMES]
    missing = [p.name for p in paths if not p.exists()]
    if missing:
        print(f"missing in {raw_dir}: {', '.join(missing)} (run python -m pipeline.fetch_pdfs)", file=sys.stderr)
        return 1
    with pdfplumber.open(paths[0]) as pdf:
        mode = choose_mode(pdf)
    print(f"mode: {mode}")
    records: list[dict] = []
    for path in paths:
        parsed = parse_text(extract_volume(path, mode))
        print(f"{path.name}: {sum(r['kind'] == 'occupation' for r in parsed)} entries, "
              f"{sum(r['kind'] == 'family' for r in parsed)} families")
        records.extend(parsed)
    records, dropped = dedupe(records)
    if not records:
        print("no entries parsed", file=sys.stderr)
        return 1
    write_jsonl(raw_dir / "descriptions.jsonl", records)
    entries = [r for r in records if r["kind"] == "occupation"]
    families = [r for r in records if r["kind"] == "family"]
    print(f"entries: {len(entries)} ({sum(bool(r['description']) for r in entries)} with a description)")
    print(f"families: {len(families)} ({sum(bool(r['description']) for r in families)} with a description)")
    print(f"entries with a pack: {sum(bool(r['qp']) for r in entries)}")
    print(f"duplicate codes dropped: {dropped}")
    titles = raw_dir / "titles.csv"
    if titles.exists():
        codes = table_codes(titles)
        described = {r["code"] for r in entries if r["description"]}
        hit = len(codes & described)
        share = hit / len(codes) if codes else 0.0
        print(f"coverage: {hit} of {len(codes)} table codes have a description ({share:.1%})")
        print(f"parsed codes not in the title table: {len({r['code'] for r in entries} - codes)}")
        print(f"T4: {'pass' if share >= T4_PASS else 'fail'} (needs {T4_PASS:.0%})")
    else:
        print("coverage: titles.csv not found, not measured")
    return 0


if __name__ == "__main__":
    sys.exit(main())
