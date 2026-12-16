"""Row-parsing tests for pipeline.load_hindi (inline strings; no PDF, no network)."""
from __future__ import annotations

from pipeline.load_hindi import parse_lines, parse_row, t6_share


def test_devanagari_row_is_parsed():
    row, reason = parse_row("6111 | खेत फसल और सब्जी उगाने वाले | कृषि")
    assert reason is None
    assert (row.code, row.name_hi, row.sector) == ("6111", "खेत फसल और सब्जी उगाने वाले", "कृषि")
    assert row.devanagari_count >= 3


def test_whitespace_is_collapsed_inside_cells():
    row, _ = parse_row(" 6112 | वृक्ष और\nझाड़ी फसल उगाने वाले | कृषि ")
    assert row.code == "6112"
    assert row.name_hi == "वृक्ष और झाड़ी फसल उगाने वाले"
    assert row.sector == "कृषि"


def test_9999_row_is_dropped():
    assert parse_row("9999 | अन्य | अन्य") == (None, "code_9999")


def test_non_numeric_and_long_codes_are_dropped():
    assert parse_row("Code | Family | Sector") == (None, "non_numeric_code")
    assert parse_row("6111.0100 | खेत | कृषि") == (None, "non_numeric_code")
    assert parse_row("61110100 | खेत | कृषि") == (None, "not_four_digits")


def test_english_row_is_not_hindi_part():
    assert parse_row("6111 | Field Crop Growers | Agriculture") == (None, "no_devanagari")


def test_garbled_row_is_kept_but_fails_the_t6_count():
    row, reason = parse_row("6111 | (cid:12)(cid:45) क | कृषि")
    assert reason is None
    assert row.devanagari_count < 3
    assert t6_share([row]) == 0.0


def test_duplicate_codes_keep_first_and_count_conflicts():
    rows, drops, conflicts = parse_lines(
        ["7115 | बढ़ई और जोड़ने वाले | निर्माण", "7115 | कुछ और नाम | निर्माण", "7115 | बढ़ई और जोड़ने वाले | निर्माण", "9999 | अन्य | अन्य"]
    )
    assert [r.name_hi for r in rows] == ["बढ़ई और जोड़ने वाले"]
    assert conflicts == 1
    assert drops["code_9999"] == 1
