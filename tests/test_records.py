"""Records, locked views, gate resolution: tiny inline inputs, no network."""
from __future__ import annotations

import json
from pathlib import Path

from pipeline.build_gate import read_draft, resolve
from pipeline.build_records import build, is_catchall, read_jsonl
from pipeline.build_texts import build_texts

HEADER = "s_no,title,nco2015,nco2004,division,sub_division,group,family\n"
TITLES = HEADER + "\n".join([
    "1,Brick Mason,7112.0100,7112.10,Craft Workers,Building Trades,Bricklayers,Bricklayers and Related Workers",
    "2,Stone Setter,7112.0200,,Craft Workers,Building Trades,Bricklayers,Bricklayers and Related Workers",
    "3,Stone Setter (copy),7112.0200,,Craft Workers,Building Trades,Bricklayers,Bricklayers and Related Workers",
    "4,Bricklayers and Related Workers; Not Elsewhere Classified,7112.0900,,Craft Workers,Building Trades,Bricklayers,Bricklayers and Related Workers",
    "5,Cook,5120.0100,,Service Workers,Personal Services,Cooks,Cooks",
    '6,"Cooks and Kitchen Staff, Other",5120.9900,,Service Workers,Personal Services,Cooks,Cooks',
    "7,Bad Row,71120100,,Craft Workers,Building Trades,Bricklayers,Bricklayers and Related Workers",
]) + "\n"


def _jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _setup(tmp_path: Path, hindi: bool = False) -> tuple[Path, Path]:
    raw, processed = tmp_path / "raw", tmp_path / "processed"
    raw.mkdir()
    (raw / "titles.csv").write_text(TITLES, encoding="utf-8")
    _jsonl(raw / "descriptions.jsonl", [
        {"kind": "occupation", "code": "7112.0100", "title": "Brick Mason", "description": "Lays bricks. " * 200,
         "qp": [{"ref": "CON/Q0101", "name": "Mason", "nsqf": "4"}]},
        {"kind": "occupation", "code": "9999.0100", "title": "Ghost", "description": "Not in table", "qp": []},
        {"kind": "family", "code": "7112", "title": "Bricklayers and Related Workers", "description": "Family text.", "qp": []},
    ])
    if hindi:
        processed.mkdir()
        (processed / "hindi_families.csv").write_text(
            "code,name_hi,sector,source\n7112,राजमिस्त्री,Construction,x\n5120,Cooks,Hospitality,x\n9998,कुछ,Other,x\n",
            encoding="utf-8")
    return raw, processed


def test_codes_are_split_and_bad_rows_counted(tmp_path):
    raw, processed = _setup(tmp_path)
    coverage = build(raw, processed)
    occ = {o["code"]: o for o in read_jsonl(processed / "occupations.jsonl")}
    first = occ["7112.0100"]
    assert (first["division_code"], first["group_code"], first["family_code"]) == ("7", "711", "7112")
    assert first["division_title"] == "Craft Workers" and first["group_title"] == "Bricklayers"
    assert coverage["rows"] == 7 and coverage["rows_bad_code"] == 1
    assert list(occ) == sorted(occ)


def test_duplicate_code_keeps_first_row(tmp_path):
    raw, processed = _setup(tmp_path)
    coverage = build(raw, processed)
    occ = {o["code"]: o for o in read_jsonl(processed / "occupations.jsonl")}
    assert occ["7112.0200"]["title"] == "Stone Setter"
    assert coverage["duplicate_rows_dropped"] == 1 and coverage["occupations"] == 5


def test_empty_nco2004_stays_empty(tmp_path):
    raw, processed = _setup(tmp_path)
    build(raw, processed)
    occ = {o["code"]: o for o in read_jsonl(processed / "occupations.jsonl")}
    assert occ["7112.0200"]["nco2004"] == "" and occ["7112.0100"]["nco2004"] == "7112.10"


def test_catchall_rule():
    assert is_catchall("Bricklayers; Not Elsewhere Classified")
    assert is_catchall("Cooks and Kitchen Staff, Other") and is_catchall("Tailors, other")
    assert not is_catchall("Other Workers Guild Member") and not is_catchall("Brick Mason")


def test_descriptions_attach_and_unknown_codes_are_dropped(tmp_path):
    raw, processed = _setup(tmp_path)
    coverage = build(raw, processed)
    occ = {o["code"]: o for o in read_jsonl(processed / "occupations.jsonl")}
    fam = {f["code"]: f for f in read_jsonl(processed / "families.jsonl")}
    assert occ["7112.0100"]["description"].startswith("Lays bricks.") and occ["7112.0100"]["qp"]
    assert occ["7112.0200"]["description"] == "" and occ["7112.0200"]["qp"] == []
    assert occ["7112.0900"]["is_catchall"] and occ["5120.9900"]["is_catchall"] and not occ["5120.0100"]["is_catchall"]
    assert "9999.0100" not in occ and coverage["descriptions_dropped_not_in_table"] == 1
    assert fam["7112"]["description"] == "Family text." and fam["5120"]["description"] == ""
    assert fam["7112"]["n_occupations"] == 3 and fam["5120"]["n_occupations"] == 2
    assert (coverage["with_description"], coverage["with_qp"], coverage["families"]) == (1, 1, 2)
    assert (processed / "families.csv").read_text(encoding="utf-8").splitlines()[0] == "code,title,division_title"


def test_hindi_name_only_when_code_exists_and_devanagari(tmp_path):
    raw, processed = _setup(tmp_path, hindi=True)
    coverage = build(raw, processed)
    fam = {f["code"]: f for f in read_jsonl(processed / "families.jsonl")}
    assert fam["7112"]["title_hi"] == "राजमिस्त्री" and fam["5120"]["title_hi"] == ""
    assert coverage["with_hindi_name"] == 1 and coverage["hindi_names_dropped_not_in_table"] == 1


def test_views_text_order_and_in_eval(tmp_path):
    raw, processed = _setup(tmp_path, hindi=True)
    build(raw, processed)
    rows = build_texts(read_jsonl(processed / "occupations.jsonl"), read_jsonl(processed / "families.jsonl"))
    assert [(r["level"], r["target"], r["view"]) for r in rows] == [
        ("occupation", "5120.0100", "title"), ("occupation", "5120.9900", "title"),
        ("occupation", "7112.0100", "title"), ("occupation", "7112.0100", "desc"),
        ("occupation", "7112.0200", "title"), ("occupation", "7112.0900", "title"),
        ("family", "5120", "family"), ("family", "7112", "family"), ("family", "7112", "hi")]
    by_key = {(r["target"], r["view"]): r for r in rows}
    assert by_key[("7112.0100", "title")]["text"] == "Brick Mason. Bricklayers and Related Workers."
    desc = by_key[("7112.0100", "desc")]["text"]
    assert desc.startswith("Brick Mason: Lays bricks.") and len(desc) == len("Brick Mason: ") + 1200
    assert by_key[("5120", "family")]["text"] == "Cooks."
    assert by_key[("7112", "family")]["text"] == "Bricklayers and Related Workers. Family text."
    assert by_key[("7112", "hi")]["text"] == "राजमिस्त्री"
    assert {r["view"]: r["in_eval"] for r in rows} == {"title": True, "desc": True, "family": True, "hi": False}
    assert all(len(r["text_sha1"]) == 40 and r["family"] == r["target"][:4] for r in rows)


def test_family_title_is_the_commonest_cell(tmp_path):
    raw, processed = _setup(tmp_path)
    extra = "8,Odd Row,7112.0300,,Craft Workers,Building Trades,Bricklayers,Odd Title\n"
    (raw / "titles.csv").write_text(TITLES + extra, encoding="utf-8")
    build(raw, processed)
    fam = {f["code"]: f for f in read_jsonl(processed / "families.jsonl")}
    assert fam["7112"]["title"] == "Bricklayers and Related Workers"


FAMILIES = [
    {"code": "7112", "title": "Bricklayers and Related Workers"},
    {"code": "5120", "title": "Cooks"},
    {"code": "8111", "title": "Miners and Quarriers"},
    {"code": "8112", "title": "Miners and Quarriers"},
]


def _draft(tmp_path: Path, *rows: str) -> list[dict[str, str]]:
    path = tmp_path / "gate_draft.csv"
    path.write_text("n,query,expected_family_title,subset,confirmed\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return read_draft(path)


def test_gate_resolves_by_exact_title_and_keeps_confirmed_only(tmp_path):
    draft = _draft(tmp_path, "1,raj mistri,  bricklayers and related WORKERS ,roman,yes",
                   "2,मोची,Cooks,deva,yes", "3,watchman,Cooks,english,yes", "4,skip me,Nothing,roman,")
    rows, problems = resolve(draft, FAMILIES)
    assert problems == [] and [r["id"] for r in rows] == ["gate-01", "gate-02", "gate-03"]
    assert rows[0] == {"id": "gate-01", "set": "gate", "split": "dev", "text": "raj mistri", "script": "latin",
                       "gold_family": "7112", "subset": "roman"}
    assert [r["script"] for r in rows] == ["latin", "devanagari", "latin"]


def test_gate_unknown_title_is_reported_not_guessed(tmp_path):
    draft = _draft(tmp_path, "1,x,Bricklayers,roman,yes", "2,y,Cooks,roman,yes", "3,z,Plumbers,roman,yes")
    rows, problems = resolve(draft, FAMILIES)
    assert len(problems) == 2 and "Bricklayers" in problems[0] and "Plumbers" in problems[1]
    assert [r["gold_family"] for r in rows] == ["5120"]


def test_gate_ambiguous_title_is_reported(tmp_path):
    draft = _draft(tmp_path, "1,khan,Miners and Quarriers,roman,yes")
    rows, problems = resolve(draft, FAMILIES)
    assert rows == [] and len(problems) == 1 and "ambiguous" in problems[0] and "8111, 8112" in problems[0]


def test_family_title_conflict_uses_published_title():
    from pipeline.build_records import family_title
    assert family_title(["Waiters", "Waiters"], "Anything") == "Waiters"
    assert family_title(["Marker, Metal", "Marker, Metal", "Blacksmiths"], "Tool Makers and Related Workers") == "Tool Makers and Related Workers"
    assert family_title(["Marker, Metal", "Marker, Metal", "Blacksmiths"], "") == "Marker, Metal"
