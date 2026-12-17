"""Q2 margin table and pre-registered decision on synthetic points; dev-only filtering. No network, no model."""
from __future__ import annotations

import json

import pytest

from evalkit.calibrate_margin import DevPoint, decide, dev_queries, is_ok, margin_table

T = 0.5


def test_m_zero_is_the_shipped_rule():
    p = DevPoint(correct=True, top_dense=0.6, margin=-0.1)  # fused top-2 has the higher dense score
    assert is_ok(p, T, 0.0) and not is_ok(p, T, 0.01)
    assert not is_ok(DevPoint(True, 0.4, 1.0), T, 0.0)


def test_table_counts():
    points = [DevPoint(True, 0.9, 0.05), DevPoint(True, 0.8, 0.005), DevPoint(False, 0.7, 0.001),
              DevPoint(False, 0.4, 0.2)]
    t = {r["m"]: r for r in margin_table(points, T, (0.0, 0.01))}
    assert (t[0.0]["n_ok"], t[0.0]["wrong_ok"], t[0.0]["correct_ok"]) == (3, 1, 2)
    assert t[0.0]["hit1_ok"] == pytest.approx(2 / 3) and t[0.0]["hit1_low"] == 0.0
    assert t[0.0]["ok_share"] == 0.75 and t[0.0]["correct_ok_share"] == 1.0
    assert (t[0.01]["n_ok"], t[0.01]["wrong_ok"], t[0.01]["correct_ok"]) == (1, 0, 1)
    assert t[0.01]["hit1_low"] == pytest.approx(1 / 3) and t[0.01]["correct_ok_share"] == 0.5


def test_decide_adopts_when_wrong_ok_falls_and_correct_kept():
    # 20 correct with wide margins, 1 correct with a narrow one, 5 wrong with narrow margins.
    points = [DevPoint(True, 0.9, 0.05)] * 20 + [DevPoint(True, 0.9, 0.004)] + [DevPoint(False, 0.9, 0.003)] * 5
    d = decide(margin_table(points, T, (0.0, 0.005, 0.1)))
    assert d["m_star"] == 0.005 and d["adopt"] is True  # correct-ok drops 1/21 = 4.8 pp
    assert (d["wrong_ok_before"], d["wrong_ok_after"]) == (5, 0)


def test_decide_rejects_when_correct_answers_drop_too_far():
    points = [DevPoint(True, 0.9, 0.004)] * 2 + [DevPoint(True, 0.9, 0.05)] * 8 + [DevPoint(False, 0.9, 0.003)] * 5
    d = decide(margin_table(points, T, (0.0, 0.005)))
    assert d["m_star"] == 0.0 and d["adopt"] is False


def test_decide_rejects_small_wrong_ok_fall():
    points = [DevPoint(True, 0.9, 0.05)] * 10 + [DevPoint(False, 0.9, 0.003)] + [DevPoint(False, 0.9, 0.05)] * 9
    d = decide(margin_table(points, T, (0.0, 0.005)))
    assert d["m_star"] == 0.005 and d["adopt"] is False  # 10 -> 9 is a 10% fall


def test_decide_requires_baseline_first():
    with pytest.raises(ValueError):
        decide(margin_table([DevPoint(True, 0.9, 0.1)], T, (0.01,)))


def test_dev_queries_drop_test_split(tmp_path):
    (tmp_path / "eval").mkdir()
    rows = {"gate.jsonl": [{"id": "gate-01", "split": "dev"}],
            "e2.jsonl": [{"id": "e2-1", "split": "test"}, {"id": "e2-2", "split": "dev"}]}
    for name, items in rows.items():
        (tmp_path / "eval" / name).write_text("".join(json.dumps(r) + "\n" for r in items), encoding="utf-8")
    assert [r["id"] for r in dev_queries(tmp_path)] == ["e2-2", "gate-01"]
