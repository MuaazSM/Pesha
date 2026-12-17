"""eval/demo.jsonl, the prepared phrasing bank: stored demo queries, never scored, append-only."""
from __future__ import annotations

import json

import pytest

from app.search.normalize import detect_script, normalize
from app.settings import ROOT

DEMO = ROOT / "eval" / "demo.jsonl"
NOTE = "prepared phrasing, AI-written; not evaluation"
FIRST_TWELVE = [
    "centring work",
    "press wala",
    "watchman",
    "maid",
    "helper at construction site",
    "cycle puncture shop",
    "delivery boy",
    "tile fitting",
    "ragpicker",
    "tea stall",
    "raj mistri ka kaam",
    "बढ़ई का काम",
]


@pytest.fixture(scope="module")
def rows() -> list[dict]:
    return [json.loads(line) for line in DEMO.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_demo_rows_are_never_scored(rows):
    assert rows
    for row in rows:
        assert row["set"] == "demo"
        assert row["gold_family"] == ""
        assert row["split"] == "none"


def test_ids_unique_and_sequential(rows):
    ids = [row["id"] for row in rows]
    assert len(set(ids)) == len(ids)
    assert [int(i.removeprefix("demo-")) for i in ids] == list(range(1, len(rows) + 1))


def test_texts_unique_after_normalize(rows):
    texts = [normalize(row["text"]) for row in rows]
    assert len(set(texts)) == len(texts)


def test_new_rows_carry_note(rows):
    for row in rows[12:]:
        assert row.get("note") == NOTE, row["id"]


def test_script_matches_detect_script(rows):
    for row in rows:
        assert row["script"] == detect_script(row["text"]), row["id"]


def test_first_twelve_unchanged(rows):
    assert [row["id"] for row in rows[:12]] == [f"demo-{n:02d}" for n in range(1, 13)]
    assert [row["text"] for row in rows[:12]] == FIRST_TWELVE
    assert all("note" not in row for row in rows[:12])
