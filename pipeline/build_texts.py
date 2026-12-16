"""Write index/texts.jsonl: the four locked views of PRD §5.2, and no others."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Any

from app.settings import get_settings
from pipeline.build_records import read_jsonl, write_jsonl

DESC_CHARS = 1200


def sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def text_row(text: str, level: str, target: str, family: str, view: str, in_eval: bool) -> dict[str, Any]:
    return {"text_sha1": sha1(text), "text": text, "level": level, "target": target,
            "family": family, "view": view, "in_eval": in_eval}


def title_text(occ: dict) -> str:
    return f"{occ['title']}. {occ['family_title']}."


def desc_text(occ: dict) -> str:
    return f"{occ['title']}: {occ['description'][:DESC_CHARS]}"


def family_text(fam: dict) -> str:
    if fam["description"]:
        return f"{fam['title']}. {fam['description'][:DESC_CHARS]}"
    return f"{fam['title']}."


def build_texts(occupations: list[dict], families: list[dict]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for occ in sorted(occupations, key=lambda o: o["code"]):
        code, fam = occ["code"], occ["family_code"]
        rows.append(text_row(title_text(occ), "occupation", code, fam, "title", True))
        if occ["description"]:
            rows.append(text_row(desc_text(occ), "occupation", code, fam, "desc", True))
    for fam in sorted(families, key=lambda f: f["code"]):
        code = fam["code"]
        rows.append(text_row(family_text(fam), "family", code, code, "family", True))
        if fam["title_hi"]:
            rows.append(text_row(fam["title_hi"], "family", code, code, "hi", False))
    return rows


def main() -> int:
    root = get_settings().data_root
    processed = root / "data" / "processed"
    for name in ("occupations.jsonl", "families.jsonl"):
        if not (processed / name).exists():
            print(f"missing {processed / name}: run pipeline.build_records first", file=sys.stderr)
            return 1
    rows = build_texts(read_jsonl(processed / "occupations.jsonl"), read_jsonl(processed / "families.jsonl"))
    write_jsonl(root / "index" / "texts.jsonl", rows)
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["view"]] = counts.get(row["view"], 0) + 1
    print(f"texts: {len(rows)} " + " ".join(f"{view}={counts[view]}" for view in sorted(counts)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
