"""Schemes by family: official links only, families only through a trade the scheme names. No network."""
from __future__ import annotations

from pipeline.build_schemes import build, is_official, quote


def test_only_official_https_sites():
    assert is_official("https://pmvishwakarma.gov.in/")
    assert is_official("https://maandhan.in/show_content.php")
    assert is_official("https://www.dof.gov.in/offerings")
    assert not is_official("http://pmvishwakarma.gov.in/")
    assert not is_official("https://pmvishwakarma.gov.in.example.com/")
    assert not is_official("https://example.com/")


def test_families_come_only_from_named_trades():
    data = {"seen_on": "2026-12-17", "schemes": [
        {"id": "pmv", "name": "PM Vishwakarma", "url": "https://pmvishwakarma.gov.in/", "for_whom": "An artisan",
         "trades": [{"trade": "Tailor (Darzi)", "family_codes": ["7531"]}, {"trade": "Boat Maker", "family_codes": []}]},
        {"id": "bad", "name": "Not official", "url": "https://example.com/", "trades": [{"trade": "x", "family_codes": ["9111"]}]},
    ]}
    out = build(data)
    assert list(out["schemes"]) == ["pmv"]
    assert out["families"] == {"7531": [{"scheme": "pmv", "trade": "Tailor (Darzi)"}]}


def test_quotes_are_marked_when_cut_and_dropped_when_only_a_lead_in():
    assert quote("Street vendors vending in city-regions.") == "Street vendors vending in city-regions."
    assert quote("An artisan working with hands and tools") == "An artisan working with hands and tools …"
    assert quote("The intended beneficiaries are:") == ""
