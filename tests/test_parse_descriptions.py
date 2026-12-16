"""Text-level tests for pipeline.parse_descriptions (no PDF, no network)."""
from __future__ import annotations

from pathlib import Path

import pytest

from pipeline.parse_descriptions import clean_lines, dedupe, join_lines, parse_text

SAMPLE = Path(__file__).parent / "fixtures" / "vol2_sample.txt"


@pytest.fixture(scope="module")
def records() -> dict[tuple[str, str], dict]:
    parsed = parse_text(SAMPLE.read_text(encoding="utf-8"))
    return {(r["kind"], r["code"]): r for r in parsed}


def test_counts(records):
    kinds = sorted(kind for kind, _ in records)
    assert kinds.count("occupation") == 3
    assert kinds.count("family") == 2


@pytest.mark.parametrize(
    "line",
    [
        "National Classification of Occupations – 2015 Division 1",
        "National Classification of Occupations – 2015 Divison 7",
        "National Classification of Occupations - 2015 Division 9",
        "VOLUME II A",
        "VOLUME IIB",
        "VOLUME II B 119",
        "18",
    ],
)
def test_headers_and_page_numbers_removed(line):
    assert clean_lines(line) == []


def test_no_header_text_leaks(records):
    for record in records.values():
        assert "National Classification" not in record["description"]
        assert "VOLUME" not in record["description"]


def test_entry_with_only_isco_block(records):
    entry = records[("occupation", "1211.0100")]
    assert entry["title"] == "General Manager, Bank"
    assert entry["description"] == (
        "General Manager, Bank organizes, controls and supervises activities of a bank."
    )
    assert entry["qp"] == []


def test_entry_with_pack_before_isco(records):
    entry = records[("occupation", "7212.0101")]
    assert entry["title"] == "Welder Fabricator"
    assert entry["description"] == "Welder Fabricator joins metal parts using water-cooled torches."
    assert entry["qp"] == [
        {"qp_nos_reference": "CSC/Q0204", "qp_nos_name": "Welder Fabricator (Structural)", "nsqf_level": "4"}
    ]


def test_blank_pack_values_skipped(records):
    entry = records[("occupation", "7212.0200")]
    assert entry["description"] == "Gas Cutter cuts metal using a gas torch."
    assert entry["qp"] == []


def test_family_block(records):
    family = records[("family", "1211")]
    assert family["title"] == "Finance Managers"
    assert family["description"] == (
        "Finance Managers plan, direct and co-ordinate the financial operations of an enterprise or organization."
    )
    assert family["qp"] == []


def test_family_stops_at_code_and_group_text_is_not_used(records):
    family = records[("family", "7212")]
    assert family["title"] == "Welders and Flame Cutters"
    assert family["description"] == "Welders and flame cutters weld and cut metal parts."
    assert all("Sheet and structural" not in r["description"] for r in records.values())


def test_hyphenated_line_end_joined_as_published():
    assert join_lines(["direct and co-", "ordinate the work"]) == "direct and co-ordinate the work"
    assert join_lines(["a dash -", "here"]) == "a dash - here"


def test_family_stops_at_division_heading():
    text = "Family 1439\nServices Managers\nServices managers plan.\nDivision\n2\nProfessionals\nProfessionals do."
    [family] = parse_text(text)
    assert family["description"] == "Services managers plan."


def test_marker_printed_mid_line_and_wrapped():
    text = "2659.0400\nContortionist\nentertains the audieISCO 08 Unit Group\nDetails:\nCode 2659\n2659.0500\nAcrobat\nPerforms."
    first, second = parse_text(text)
    assert first["description"] == "entertains the audie"
    assert second["code"] == "2659.0500"


def test_marker_without_inner_space():
    text = "3322.0101\nManager\nManages.\nQualification Pack Details:\nQP NOS Reference ASC/Q0607\nNSQF Level 6 ISCO 08Unit Group Details:\nCode 3322"
    [entry] = parse_text(text)
    assert entry["qp"] == [{"qp_nos_reference": "ASC/Q0607", "nsqf_level": "6"}]


def test_code_glued_to_previous_line():
    text = "Title Electrical Engineering\nTechnicians3113.9900\nElectrical Technicians, Other\nThey do other work."
    [entry] = parse_text(text)
    assert entry["code"] == "3113.9900"
    assert entry["title"] == "Electrical Technicians, Other"
    assert entry["description"] == "They do other work."


def test_code_in_prose_after_a_space_is_not_split():
    assert clean_lines("as listed under 3113.9900") == ["as listed under 3113.9900"]


def test_description_kept_as_published():
    text = "9999.0100\nSomeone, Odd\nSomeone, Odd recieves  goods; spelling  as printed.\nISCO 08 Unit Group Details:"
    [entry] = parse_text(text)
    assert entry["description"] == "Someone, Odd recieves goods; spelling as printed."


def test_dedupe_sorts_and_counts():
    rows = [
        {"kind": "occupation", "code": "2.2", "title": "b"},
        {"kind": "family", "code": "1111", "title": "f"},
        {"kind": "occupation", "code": "2.2", "title": "c"},
    ]
    kept, dropped = dedupe(rows)
    assert dropped == 1
    assert [r["code"] for r in kept] == ["1111", "2.2"]
    assert kept[1]["title"] == "b"
