"""Q3 fusion-weight sweep and pre-registered decision on synthetic inputs. No network, no model."""
from __future__ import annotations

import numpy as np
import pytest

from evalkit.sweep_fusion import QueryChannels, decide, sweep_table


def _trap(group: str) -> QueryChannels:
    """Dense ranks gold family 0 first; BM25 matches only family 1 (a lexical trap)."""
    return QueryChannels(group, 0, np.array([0.9, 0.8, 0.7]), np.array([0.0, 5.0, 0.0]))


def _agree(group: str) -> QueryChannels:
    """Dense puts gold family 2 second; BM25 matches only family 2, so BM25 helps."""
    return QueryChannels(group, 2, np.array([0.9, 0.5, 0.85]), np.array([0.0, 0.0, 3.0]))


def test_weight_zero_is_dense_only_and_bm25_trap_flips_top1():
    t = {r["w_bm25"]: r for r in sweep_table([_trap("e2")], (0.0, 0.5), (60,), top_n=50)}
    assert t[0.0]["dev"]["hit1_n"] == 1 and t[0.0]["dev"]["mrr5"] == 1.0
    assert t[0.5]["dev"]["hit1_n"] == 0 and t[0.5]["dev"]["hit5_n"] == 1
    assert t[0.5]["dev"]["mrr5"] == pytest.approx(0.5)


def test_groups_are_reported_separately_and_combined():
    rows = sweep_table([_trap("e2"), _agree("gate")], (0.0, 0.5), (60,))
    t = {r["w_bm25"]: r for r in rows}
    assert (t[0.0]["e2"]["n"], t[0.0]["gate"]["n"], t[0.0]["dev"]["n"]) == (1, 1, 2)
    assert (t[0.0]["e2"]["hit1_n"], t[0.0]["gate"]["hit1_n"], t[0.0]["dev"]["hit1_n"]) == (1, 0, 1)
    assert (t[0.5]["e2"]["hit1_n"], t[0.5]["gate"]["hit1_n"], t[0.5]["dev"]["hit1_n"]) == (0, 1, 1)
    assert [r["w_bm25"] for r in rows] == [0.0, 0.5]


def _row(w: float, dev1: int, dev5: int, gate1: int, n: int = 100, n_gate: int = 30) -> dict:
    def m(h1: int, h5: int, k: int) -> dict:
        return {"n": k, "hit1_n": h1, "hit5_n": h5, "hit1": h1 / k, "hit5": h5 / k, "mrr5": 0.0}
    return {"rrf_k": 60, "w_bm25": w, "dev": m(dev1, dev5, n), "gate": m(gate1, gate1, n_gate), "e2": m(0, 0, 1)}


def test_decide_adopts_only_when_all_three_conditions_hold():
    base = _row(0.5, 70, 90, 15)
    assert decide([_row(0.25, 72, 90, 15), base])["adopt"] is True            # +2 pp, Hit@5 kept, gate kept
    assert decide([_row(0.25, 71, 90, 15), base])["adopt"] is False           # +1 pp < 1.5
    assert decide([_row(0.25, 72, 89, 15), base])["adopt"] is False           # Hit@5 falls 1 pp > 0.5
    assert decide([_row(0.25, 72, 90, 14), base])["adopt"] is False           # gate Hit@1 falls


def test_decide_threshold_is_inclusive_and_picks_best_then_nearest():
    base = _row(0.5, 140, 180, 15, n=200)
    assert decide([_row(0.0, 143, 179, 15, n=200), base])["w_bm25"] == 0.0   # exactly +1.5 pp, -0.5 pp
    d = decide([_row(0.0, 75, 90, 15), _row(0.25, 75, 90, 15), base, _row(1.0, 73, 90, 15)])
    assert d["w_bm25"] == 0.25 and sorted(d["qualifying"]) == [0.0, 0.25, 1.0]


def test_decide_requires_the_shipped_cell():
    with pytest.raises(ValueError):
        decide([_row(0.25, 70, 90, 15)])
