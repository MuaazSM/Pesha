"""scripts/first_screen.py: gold lookup and the report text (no network, no key)."""
from __future__ import annotations

import json

from scripts.first_screen import gold_for, render


def write_set(root, name, rows):
    folder = root / "eval"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                          encoding="utf-8")


def test_gold_for_skips_empty_gold_and_matches_normalized_text(tmp_path):
    write_set(tmp_path, "demo", [{"text": "Courier  wala", "gold_family": ""}])
    write_set(tmp_path, "s1", [{"text": "courier wala", "gold_family": "9621"}])
    assert gold_for(tmp_path, "courier wala") == ("9621", "s1")
    assert gold_for(tmp_path, "something else") is None


def fam(code, title):
    return {"family_code": code, "family_title": title}


def test_render_marks_gold_and_handles_empty_keyword_list():
    body = {"state": "ok", "embed_source": "cache", "keyword_results": [],
            "results": [fam("9621", "Messengers"), fam("5243", "Door-to-Door Salespersons")]}
    text = render("courier wala", "9621", "s1", body)
    assert "1. 9621 Messengers (gold)" in text
    assert "no results" in text
    assert "Gold family: 9621 (from eval/s1.jsonl)" in text
