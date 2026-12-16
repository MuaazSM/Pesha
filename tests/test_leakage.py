"""Leakage checks on the real repository data (data/, index/, eval/). Each check skips when its files are absent.

- every `hi` row has in_eval false (texts.jsonl and vector_meta.jsonl);
- no E2 key equals the key of a 2015 occupation title in its gold family (§8.2);
- E2 dev and test keys are disjoint;
- index/texts.jsonl has no view other than title, desc, family, hi (alternate titles are never indexed; §4).
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

import pytest

from app.settings import ROOT

VIEWS = {"title", "desc", "family", "hi"}


def _need(*parts: str) -> Path:
    path = ROOT.joinpath(*parts)
    if not path.exists():
        pytest.skip(f"{'/'.join(parts)} not present yet")
    return path


def _jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def title_key(title: str) -> str:
    """§8.2: lower-case, punctuation removed, tokens sorted."""
    text = "".join(ch for ch in unicodedata.normalize("NFC", title).lower()
                   if not unicodedata.category(ch).startswith("P"))
    return " ".join(sorted(text.split()))


@pytest.mark.parametrize("parts", [("index", "texts.jsonl"), ("index", "vector_meta.jsonl")])
def test_hindi_rows_are_not_in_eval(parts):
    rows = _jsonl(_need(*parts))
    bad = [r for r in rows if r.get("view") == "hi" and r.get("in_eval") is not False]
    assert not bad, f"{len(bad)} hi rows with in_eval not false, first: {bad[0]}"


def test_index_views_are_only_the_locked_four():
    rows = _jsonl(_need("index", "texts.jsonl"))
    views = {r.get("view") for r in rows}
    assert views <= VIEWS, f"unexpected views: {sorted(map(str, views - VIEWS))}"


def test_e2_keys_differ_from_2015_titles_in_gold_family():
    e2 = _jsonl(_need("eval", "e2.jsonl"))
    occupations = _jsonl(_need("data", "processed", "occupations.jsonl"))
    keys_by_family: dict[str, set[str]] = {}
    for occ in occupations:
        keys_by_family.setdefault(occ["family_code"], set()).add(title_key(occ["title"]))
    leaks = [r for r in e2 if title_key(r["text"]) in keys_by_family.get(str(r["gold_family"]), set())]
    assert not leaks, f"{len(leaks)} E2 rows equal a 2015 title in their gold family, first: {leaks[0]}"


def test_e2_dev_and_test_keys_are_disjoint():
    e2 = _jsonl(_need("eval", "e2.jsonl"))
    dev = {title_key(r["text"]) for r in e2 if r.get("split") == "dev"}
    test = {title_key(r["text"]) for r in e2 if r.get("split") == "test"}
    both = sorted(dev & test)
    assert not both, f"{len(both)} keys in both dev and test, first: {both[0]!r}"
