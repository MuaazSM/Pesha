"""Apprenticeship openings by family: official links only, newest first, repeats once. No network."""
from __future__ import annotations

from pipeline.build_apprenticeships import PREFIX, build


def row(i, code="7531", title="Tailor (General)", employer="E", location="L", posted="2026-12-01", url=None):
    return {"family_code": code, "id": str(i), "title": title, "employer": employer, "location": location,
            "stipend": "9000", "posted": posted, "url": url or f"{PREFIX}{i}", "seen_on": "2026-12-17"}


def test_newest_first_and_repeats_once():
    out = build([row(1, posted="2026-11-01", employer="A"), row(2, posted="2026-12-10", employer="B"),
                 row(3, posted="2026-12-09", employer="B")])
    assert [r["employer"] for r in out["families"]["7531"]] == ["B", "A"]
    assert out["seen_on"] == "2026-12-17"


def test_only_portal_links():
    assert build([row(1, url="https://example.com/x")])["families"] == {}
