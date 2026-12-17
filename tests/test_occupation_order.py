"""Q4 within-family occupation order on synthetic inputs. No network, no model, no eval data."""
from __future__ import annotations

import pytest

from evalkit.metrics import proportion
from evalkit.occupation_order import (attach_codes, better_than_code, catchall_share, code_order, dev_rows_with_code,
                                      occupation_hits, occupations_by_2004, score_order, single_occupation_rows)
from pipeline.build_eval import build_e2, split_for, title_key

OCCS = [
    {"code": "7111.0100", "title": "Mason", "family_code": "7111", "nco2004": "7122.10"},
    {"code": "7111.0200", "title": "Bricklayer", "family_code": "7111", "nco2004": "7122.10;7122.20"},
    {"code": "7111.9900", "title": "Other Masons", "family_code": "7111", "nco2004": "7122.30"},
    {"code": "8122.0100", "title": "Polisher", "family_code": "8122", "nco2004": "8223.72"},
    {"code": "9111.0100", "title": "Cleaner", "family_code": "9111", "nco2004": "7122.40"},
    {"code": "9112.0100", "title": "Sweeper", "family_code": "9112", "nco2004": "7122.40"},
]


def _dev_title(stem: str) -> str:
    """A synthetic title whose key splits to dev (search a numbered suffix deterministically)."""
    for i in range(200):
        title = f"{stem} Worker {chr(65 + i % 26)}{chr(65 + i // 26)}"
        if split_for(title_key(title)) == "dev":
            return title
    raise AssertionError("no dev title found")


def _test_title(stem: str) -> str:
    for i in range(200):
        title = f"{stem} Hand {chr(65 + i % 26)}{chr(65 + i // 26)}"
        if split_for(title_key(title)) == "test":
            return title
    raise AssertionError("no test title found")


def test_occupations_by_2004_parses_multi_code_cells():
    by = occupations_by_2004(OCCS)
    assert by["7122.10"] == ["7111.0100", "7111.0200"]
    assert by["7122.20"] == ["7111.0200"]
    assert by["7122.40"] == ["9111.0100", "9112.0100"]


def test_dev_rows_follow_the_builder_and_skip_test_keys():
    a, b, t = _dev_title("Brick"), _dev_title("Polish"), _test_title("Stone")
    index = [
        {"title": a, "nco2004": "7122.20"},
        {"title": a, "nco2004": "7122.10"},        # duplicate key: first line wins
        {"title": b, "nco2004": "8223.72"},
        {"title": t, "nco2004": "7122.30"},        # test key
        {"title": "Mason", "nco2004": "7122.10"},  # equals a 2015 title in the family
        {"title": "Anyone", "nco2004": "7122.40"},  # two families
        {"title": "Nobody", "nco2004": "bad"},
    ]
    derived = dev_rows_with_code(index, OCCS)
    assert [(d["text"], d["gold_family"], d["nco2004"]) for d in derived] == [
        (a, "7111", "7122.20"), (b, "8122", "8223.72")]
    built, _ = build_e2(index, OCCS)
    dev = [r for r in built if r["split"] == "dev"]
    rows = attach_codes(dev, derived)
    assert [r["nco2004"] for r in rows] == ["7122.20", "8223.72"]
    assert all(r["split"] == "dev" for r in rows)


def test_attach_codes_rejects_a_mismatch():
    e2 = [{"id": "e2-00001", "text": "X", "gold_family": "7111", "split": "dev"}]
    with pytest.raises(ValueError):
        attach_codes(e2, [{"text": "Y", "gold_family": "7111", "nco2004": "7122.10"}])
    with pytest.raises(ValueError):
        attach_codes(e2, [])


def test_single_occupation_rows_keep_only_one_to_one_codes():
    rows = [{"id": "1", "nco2004": "7122.10"}, {"id": "2", "nco2004": "7122.20"}, {"id": "3", "nco2004": "7122.30"}]
    out = single_occupation_rows(rows, occupations_by_2004(OCCS))
    assert [(r["id"], r["gold_occupation"]) for r in out] == [("2", "7111.0200"), ("3", "7111.9900")]


def test_score_order_breaks_ties_by_code_and_code_order_sorts():
    members = ["7111.0200", "7111.0100", "7111.9900"]
    scores = {"7111.0100": 0.5, "7111.0200": 0.5, "7111.9900": 0.9}
    assert score_order(members, scores) == ["7111.9900", "7111.0100", "7111.0200"]
    assert code_order(members) == ["7111.0100", "7111.0200", "7111.9900"]


def test_occupation_hits_counts_hit1_and_hit3():
    orders = [["a", "b", "c", "d"], ["b", "a", "c", "d"], ["b", "c", "d", "a"]]
    m = occupation_hits(orders, ["a", "a", "a"], k=3)
    assert m["n"] == 3
    assert (m["hit1"]["hits"], m["hit3"]["hits"]) == (1, 2)
    with pytest.raises(ValueError):
        occupation_hits(orders, ["a"])


def test_better_than_code_needs_five_points_and_separate_intervals():
    def res(h: int, n: int) -> dict:
        return {"hit1": proportion(h, n)}
    assert better_than_code(res(80, 100), res(40, 100))
    assert not better_than_code(res(45, 100), res(40, 100))    # gain under 5 points
    assert not better_than_code(res(6, 10), res(4, 10))        # 20 points but intervals overlap
    assert not better_than_code(res(40, 100), res(80, 100))


def test_catchall_share():
    share = catchall_share(["7111.9900", "7111.0100"], {"7111.9900": True, "7111.0100": False})
    assert (share["hits"], share["n"]) == (1, 2)
