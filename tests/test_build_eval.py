"""Tests for pipeline.parse_index2004, pipeline.build_eval and pipeline.build_e3 on inline fixtures (no network)."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

from app.settings import reset_settings
from pipeline import build_e3, build_eval, parse_index2004
from pipeline.build_eval import build_e1, build_e2, split_for, title_key


def occ(code: str, title: str, family: str, nco2004: str) -> dict:
    return {"code": code, "title": title, "family_code": family, "nco2004": nco2004}


OCCUPATIONS = [
    occ("7112.0100", "Mason", "7112", "7122.10"),
    occ("7112.0200", "Bricklayer, Construction", "7112", "7122.20"),
    occ("7531.0100", "Tailor, General", "7531", "7433.10"),
    occ("7531.0200", "Dressmaker", "7531", "7433.10"),
    occ("9999.0100", "Odd Job A", "9998", "9000.10"),
    occ("9999.0200", "Odd Job B", "9997", "9000.10"),
    occ("8888.0100", "No Mapping", "8888", ""),
    occ("7222.0100", "Fitter", "7222", "7232.50; 7232.70"),
]


def line(title: str, code: str, old: str = "8-31.20") -> dict[str, str]:
    return {"title": title, "nco2004": code, "nco1968": old}


# ------------------------------------------------------------------------------------------------ key and split

def test_title_key_matches_section_8_2():
    assert title_key("Tailor, General") == "general tailor"
    assert title_key("General  TAILOR.") == "general tailor"


def test_split_uses_last_hex_digit_of_sha1():
    for key in ("a", "b", "general tailor", "mason"):
        digit = hashlib.sha1(key.encode("utf-8")).hexdigest()[-1]
        assert split_for(key) == ("dev" if digit in "012" else "test")


# ------------------------------------------------------------------------------------------------ E2 rules

def test_e2_keeps_single_family_line_with_gold_family():
    rows, _ = build_e2([line("Mason, Stone", "7122.10")], OCCUPATIONS)
    assert rows == [{"id": "e2-00001", "set": "e2", "split": split_for("mason stone"), "text": "Mason, Stone",
                     "script": "latin", "gold_family": "7112"}]


def test_e2_drops_line_equal_to_2015_title_in_same_family():
    rows, counts = build_e2([line("General Tailor", "7433.10"), line("TAILOR, general", "7433.10"),
                             line("Construction Bricklayer", "7122.20")], OCCUPATIONS)
    assert rows == []
    assert counts["equals_2015_title"] == 3


def test_e2_same_key_as_title_in_other_family_is_kept():
    rows, _ = build_e2([line("Dressmaker", "7122.10")], OCCUPATIONS)
    assert [r["gold_family"] for r in rows] == ["7112"]


def test_e2_drops_code_mapping_to_several_families():
    rows, counts = build_e2([line("Helper, General", "9000.10")], OCCUPATIONS)
    assert rows == [] and counts["multi_family"] == 1


def test_e2_drops_empty_or_unknown_2004_code():
    index = [line("Something", ""), line("Other Thing", "1234.56")]
    rows, counts = build_e2(index, OCCUPATIONS)
    assert rows == []
    assert counts["no_code"] == 1 and counts["code_not_in_table"] == 1


def test_e2_empty_table_cells_never_match():
    assert "" not in build_eval.families_by_2004(OCCUPATIONS)


def test_e2_matches_a_code_inside_a_multi_code_cell():
    rows, _ = build_e2([line("Fitter, Pipe", "7232.70")], OCCUPATIONS)
    assert [r["gold_family"] for r in rows] == ["7222"]


def test_e2_dedupes_by_key_before_split():
    index = [line("Stone Mason", "7122.10"), line("Mason, Stone", "7122.10"), line("mason stone.", "7122.20")]
    rows, counts = build_e2(index, OCCUPATIONS)
    assert [r["text"] for r in rows] == ["Stone Mason"]
    assert counts["duplicate_key"] == 2
    keys = {title_key(r["text"]) for r in rows}
    dev = {title_key(r["text"]) for r in rows if r["split"] == "dev"}
    test = {title_key(r["text"]) for r in rows if r["split"] == "test"}
    assert keys == dev | test and not dev & test


# ------------------------------------------------------------------------------------------------ E1

def test_e1_keeps_known_codes_with_devanagari_names():
    hindi = [{"code": "7112", "name_hi": "राजमिस्त्री", "sector": "", "source": ""},
             {"code": "9999", "name_hi": "अन्य", "sector": "", "source": ""},
             {"code": "7531", "name_hi": "Tailor", "sector": "", "source": ""},
             {"code": "7531", "name_hi": "दर्जी", "sector": "", "source": ""}]
    rows = build_e1(hindi, {"7112", "7531"})
    assert rows == [
        {"id": "e1-00001", "set": "e1", "split": "test", "text": "राजमिस्त्री", "script": "devanagari",
         "gold_family": "7112"},
        {"id": "e1-00002", "set": "e1", "split": "test", "text": "दर्जी", "script": "devanagari",
         "gold_family": "7531"},
    ]


# ------------------------------------------------------------------------------------------------ 2004 index parser

def test_parse_index_lines_joins_wraps_and_skips_headers():
    lines = ["ALPHABETICAL INDEX", "Title NCO-2004 NCO-1968", "A",
             "Abrasive Grader 8112.30 9-99.10",
             "Accountant, Cost and Works 2411.20 0-11.30",
             "(Chartered)", "12", "B", "Baker 7412.10 7-76.10"]
    assert parse_index2004.parse_lines(lines) == [
        {"title": "Abrasive Grader", "nco2004": "8112.30", "nco1968": "9-99.10"},
        {"title": "Accountant, Cost and Works (Chartered)", "nco2004": "2411.20", "nco1968": "0-11.30"},
        {"title": "Baker", "nco2004": "7412.10", "nco1968": "7-76.10"},
    ]


# ------------------------------------------------------------------------------------------------ main() wiring

@pytest.fixture
def root(tmp_path, monkeypatch) -> Path:
    monkeypatch.setenv("NCO_DATA_ROOT", str(tmp_path))
    reset_settings()
    (tmp_path / "eval").mkdir()
    (tmp_path / "data" / "processed").mkdir(parents=True)
    families = [{"code": c, "title": c} for c in ("7112", "7531", "7222", "8888", "9997", "9998")]
    _write_jsonl(tmp_path / "data" / "processed" / "families.jsonl", families)
    _write_jsonl(tmp_path / "data" / "processed" / "occupations.jsonl", OCCUPATIONS)
    yield tmp_path
    reset_settings()


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def test_parse_index_main_fails_when_pdf_missing(root, capsys):
    assert parse_index2004.main() == 1
    assert "AlphabeticalIndex.pdf" in capsys.readouterr().err


def test_build_eval_main_writes_e2_and_skips_e1_without_hindi(root, capsys):
    _write_csv(root / "data" / "raw" / "index2004.csv", ["title", "nco2004", "nco1968"],
               [["Mason, Stone", "7122.10", "8-01.10"], ["Dressmaker", "7433.10", "7-91.10"]])
    assert build_eval.main() == 0
    rows = _read_jsonl(root / "eval" / "e2.jsonl")
    assert [r["text"] for r in rows] == ["Mason, Stone"]
    assert not (root / "eval" / "e1.jsonl").exists()
    assert "e1 skipped" in capsys.readouterr().out


def test_build_eval_main_writes_e1_when_hindi_present(root):
    _write_csv(root / "data" / "raw" / "index2004.csv", ["title", "nco2004", "nco1968"], [])
    _write_csv(root / "data" / "processed" / "hindi_families.csv", ["code", "name_hi", "sector", "source"],
               [["7112", "राजमिस्त्री", "", ""], ["1234", "अज्ञात", "", ""]])
    assert build_eval.main() == 0
    assert [r["gold_family"] for r in _read_jsonl(root / "eval" / "e1.jsonl")] == ["7112"]


def test_build_eval_main_fails_when_index_csv_missing(root, capsys):
    assert build_eval.main() == 1
    assert "index2004.csv" in capsys.readouterr().err


# ------------------------------------------------------------------------------------------------ E3

def _e3_inputs(root: Path, resolved: list[list[str]] | None = None) -> None:
    ev = root / "eval"
    _write_csv(ev / "e3_raw.csv", ["id", "person", "text"],
               [["e3-001", "P01", "raj mistri"], ["e3-002", "P02", "दर्जी हूँ"], ["e3-003", "P03", "fitter"],
                ["e3-004", "P04", "odd jobs"]])
    _write_csv(ev / "e3_labels_a.csv", ["id", "family_code"],
               [["e3-001", "7112"], ["e3-002", "7531"], ["e3-003", "7222"], ["e3-004", "9997"]])
    _write_csv(ev / "e3_labels_b.csv", ["id", "family_code"],
               [["e3-001", "7112"], ["e3-002", "7531"], ["e3-003", "8888"], ["e3-004", "9998"]])
    if resolved is not None:
        _write_csv(ev / "e3_resolved.csv", ["id", "family_code"], resolved)


def test_build_e3_refuses_when_e3_already_embedded(root, capsys):
    _e3_inputs(root)
    _write_jsonl(root / "eval" / "query_meta.jsonl", [{"row": 0, "key": "k", "text": "x", "set": "e3"}])
    assert build_e3.main() == 1
    assert "refused" in capsys.readouterr().err
    assert not (root / "eval" / "e3.jsonl").exists()


def test_build_e3_runs_when_query_meta_has_no_e3(root):
    _e3_inputs(root)
    _write_jsonl(root / "eval" / "query_meta.jsonl", [{"row": 0, "key": "k", "text": "x", "set": "e2"}])
    assert build_e3.main() == 0


def test_build_e3_keeps_agreed_and_lists_disagreements(root, capsys):
    _e3_inputs(root)
    assert build_e3.main() == 0
    rows = _read_jsonl(root / "eval" / "e3.jsonl")
    assert rows == [
        {"id": "e3-001", "set": "e3", "split": "test", "text": "raj mistri", "script": "latin",
         "gold_family": "7112", "person": "P01", "label_a": "7112", "label_b": "7112"},
        {"id": "e3-002", "set": "e3", "split": "test", "text": "दर्जी हूँ", "script": "devanagari",
         "gold_family": "7531", "person": "P02", "label_a": "7531", "label_b": "7531"},
    ]
    with (root / "eval" / "e3_disagreements.csv").open(encoding="utf-8", newline="") as fh:
        assert [r["id"] for r in csv.DictReader(fh)] == ["e3-003", "e3-004"]
    out = capsys.readouterr().out
    assert "agreement rate: 0.500 (2/4)" in out and "dropped: 0; unresolved: 2" in out


def test_build_e3_applies_resolutions_and_drops(root, capsys):
    _e3_inputs(root, resolved=[["e3-003", "7222"], ["e3-004", "drop"]])
    assert build_e3.main() == 0
    rows = _read_jsonl(root / "eval" / "e3.jsonl")
    assert [(r["id"], r["gold_family"], r["label_a"], r["label_b"]) for r in rows] == [
        ("e3-001", "7112", "7112", "7112"), ("e3-002", "7531", "7531", "7531"), ("e3-003", "7222", "7222", "8888")]
    with (root / "eval" / "e3_disagreements.csv").open(encoding="utf-8", newline="") as fh:
        assert list(csv.DictReader(fh)) == []
    out = capsys.readouterr().out
    assert "agreement rate: 0.500 (2/4)" in out and "dropped: 1; unresolved: 0" in out


def test_build_e3_refuses_unknown_gold_code(root, capsys):
    _e3_inputs(root, resolved=[["e3-003", "4444"], ["e3-004", "drop"]])
    assert build_e3.main() == 1
    assert "4444" in capsys.readouterr().err
