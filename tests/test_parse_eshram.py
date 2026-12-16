"""e-Shram code list: the row-merging functions (synthetic words, no PDF) and the eshram field on search results."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.settings import get_settings
from app.state import build_runtime, get_runtime, load_eshram
from pipeline.parse_eshram import Line, Word, check_bands, group_lines, merge_rows, sno_gaps
from tests.conftest import FIXTURES

# x positions inside each column: S.No, code, family name, sector, job role (rules at 72, 162, 333, 428).
X = (51.0, 114.0, 167.0, 338.0, 433.0)


def words(page: int, top: float, cells: tuple[str, ...]) -> list[Word]:
    out = []
    for x, cell in zip(X, cells):
        offset = 0.0
        for token in cell.split():
            out.append(Word(page, top, x + offset, token))
            offset += 5.0 * (len(token) + 1)
    return out


def test_continuation_lines_join_the_right_cells():
    page = (words(1, 74.5, ("S.No", "Occupation Code", "Sector Name", "Family Name", "Job Role/Occupation"))
            + words(1, 87.2, ("9", "6112.0701", "Tree and Shrub Crop Growers", "Agriculture", "Bamboo Grower"))
            + words(1, 99.9, ("10", "7315.1000", "Glass Makers, Cutters, Grinders and", "Capital Goods &",
                              "Bead Maker (Glass)"))
            + words(1, 109.0, ("", "", "Finishers", "Manufacturing", ""))
            + words(1, 124.0, ("11", "7412.0203", "Electrical Mechanics and Fitters", "Capital Goods &",
                               "Iron & Steel - Fitter Electrical"))
            + words(1, 133.1, ("", "", "", "Manufacturing", "Assembly")))
    rows, orphans = merge_rows(group_lines(page))
    assert orphans == []
    assert [r["sno"] for r in rows] == [9, 10, 11]
    assert rows[0]["job_role"] == "Bamboo Grower"
    assert rows[1]["family_name"] == "Glass Makers, Cutters, Grinders and Finishers"
    assert rows[1]["sector"] == "Capital Goods & Manufacturing"
    assert rows[1]["job_role"] == "Bead Maker (Glass)"
    assert rows[2]["family_name"] == "Electrical Mechanics and Fitters"
    assert rows[2]["job_role"] == "Iron & Steel - Fitter Electrical Assembly"


def test_a_row_continues_across_a_page_break():
    lines = [Line(1, 700.0, ("5", "5312", "Tutors and Other Teacher Aides (Home", "Education", "Tutors")),
             Line(2, 75.0, ("", "", "tutors etc)", "", "(Home tutors)"))]
    rows, orphans = merge_rows(lines)
    assert orphans == []
    assert rows[0]["family_name"] == "Tutors and Other Teacher Aides (Home tutors etc)"
    assert rows[0]["job_role"] == "Tutors (Home tutors)"


def test_text_before_any_row_and_non_numeric_sno_text_are_reported_not_merged():
    lines = [Line(1, 70.0, ("", "", "stray", "", "")),
             Line(1, 80.0, ("1", "6111.0100", "Field Crop", "Agriculture", "Cultivator")),
             Line(1, 90.0, ("x", "", "", "", ""))]
    rows, orphans = merge_rows(lines)
    assert len(rows) == 1 and len(orphans) == 2


def test_gaps_and_rule_spanning_rows_are_found():
    assert sno_gaps([1, 2, 4, 5]) == [3]
    assert sno_gaps([1, 2, 3]) == []
    row = {"sno": 7, "page": 1, "tops": [100.0, 110.0]}
    assert check_bands([row], {1: [95.0, 120.0]}) == []
    assert check_bands([row], {1: [95.0, 105.0, 120.0]}) == [7]


def test_lowest_sno_wins_and_a_missing_file_is_empty(tmp_path):
    mapping = load_eshram(FIXTURES / "data" / "processed" / "eshram.jsonl")
    assert mapping["9003.0200"] == {"job_role": "Fixture Harvest Worker", "sector": "Fixture Agriculture"}
    assert load_eshram(tmp_path / "eshram.jsonl") == {}


def test_search_rows_carry_the_eshram_field(stub_embedder):
    app.dependency_overrides[get_runtime] = lambda: build_runtime(get_settings(), api=stub_embedder)
    try:
        body = TestClient(app).post("/api/search", json={"q": "occ:9003.0200"}).json()
    finally:
        app.dependency_overrides.clear()
    hits = {o["code"]: o for card in body["results"] for o in card["occupations"]}
    assert hits["9003.0200"]["eshram"] == {"job_role": "Fixture Harvest Worker", "sector": "Fixture Agriculture"}
    others = [o for code, o in hits.items() if code not in ("9003.0200", "9001.0100")]
    assert others and all(o["eshram"] is None for o in others)


def test_the_eshram_field_does_not_change_ranking(stub_embedder):
    with_map = build_runtime(get_settings(), api=stub_embedder)
    without = build_runtime(get_settings(), api=stub_embedder)
    without.index.eshram = {}

    def ranked(runtime):
        body = runtime.service.search("occ:9003.0200", compare=True)
        return [(c["family_code"], c["score"], [(o["code"], o["dense"]) for o in c["occupations"]])
                for c in body["results"] + body["keyword_results"]]

    assert ranked(with_map) == ranked(without)
