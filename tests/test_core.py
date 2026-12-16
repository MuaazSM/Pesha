"""Search core: normalize, dense, lexical, fuse. Fixtures and hand-built arrays only (no network, no key)."""
from __future__ import annotations

import json

import numpy as np
import pytest

from app.search import dense, fuse, lexical, normalize


def _unit(rows):
    a = np.asarray(rows, dtype=np.float32)
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def _jsonl(path):
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


# ---------- normalize ----------

def test_normalize_nfc_whitespace_trim_cap():
    assert normalize.normalize("  press \t\n wala  ") == "press wala"
    decomposed = "é"
    assert normalize.normalize(decomposed) == "é"
    assert len(normalize.normalize("x" * 900)) == 500
    assert normalize.normalize("abc def", max_chars=4) == "abc"


def test_query_ok():
    assert normalize.query_ok("ab")
    assert normalize.query_ok("12")
    assert not normalize.query_ok("a")
    assert not normalize.query_ok(" ?! . ")
    assert not normalize.query_ok("")


@pytest.mark.parametrize("text,expected", [
    ("press wala", "latin"),
    ("मैं कपड़े सिलता हूँ", "devanagari"),
    ("நான் தையல்காரர்", "tamil"),
    ("मैं press वाला हूँ", "devanagari"),
    ("main दर्जी hoon aur kapde silta", "latin"),
    ("12345", "none"),
    ("", "none"),
])
def test_detect_script(text, expected):
    assert normalize.detect_script(text) == expected


def test_tokens_lowercase_stoplist_and_marks():
    assert normalize.tokens("I am a Driver of the TRUCK, 24x7!") == ["driver", "truck", "24x7"]
    assert normalize.tokens("कपड़े सिलता") == ["कपड़े", "सिलता"]
    assert normalize.tokens("work job my") == []


# ---------- dense ----------

def test_family_dense_max_over_rows():
    V = _unit([[1, 0], [0.6, 0.8], [0, 1], [-1, 0]])
    row_family = np.array([0, 0, 1, 2])
    q = _unit([1, 0])
    fam = dense.family_dense(V, row_family, q)
    assert fam.shape == (3,)
    np.testing.assert_allclose(fam, [1.0, 0.0, -1.0], atol=1e-6)


def test_family_dense_masked_rows_ignored():
    V = _unit([[1, 0], [0.6, 0.8], [0, 1]])
    row_family = np.array([0, 0, 1])
    q = _unit([1, 0])
    fam = dense.family_dense(V, row_family, q, row_mask=np.array([False, True, True]))
    np.testing.assert_allclose(fam, [0.6, 0.0], atol=1e-6)


def test_occupation_dense_max_ignores_family_rows():
    V = _unit([[1, 0], [0.6, 0.8], [0, 1], [1, 0]])
    row_occ = np.array([0, 0, 1, -1])
    q = _unit([0, 1])
    occ = dense.occupation_dense(V, row_occ, q, n_occ=3)
    np.testing.assert_allclose(occ, [0.8, 1.0, -1.0], atol=1e-6)
    masked = dense.occupation_dense(V, row_occ, q, n_occ=3, row_mask=np.array([True, False, True, True]))
    np.testing.assert_allclose(masked, [0.0, 1.0, -1.0], atol=1e-6)


def test_family_dense_on_fixture_index(fixture_data_root):
    V = np.load(fixture_data_root / "index" / "vectors.f16.npy").astype(np.float32)
    meta = _jsonl(fixture_data_root / "index" / "vector_meta.jsonl")
    fam_codes = sorted({m["family"] for m in meta})
    row_family = np.array([fam_codes.index(m["family"]) for m in meta])
    target_row = next(m for m in meta if m["level"] == "occupation" and m["view"] == "title")
    q = V[target_row["row"]]
    q = q / np.linalg.norm(q)
    fam = dense.family_dense(V, row_family, q)
    assert len(fam) == len(fam_codes)
    assert fam_codes[int(np.argmax(fam))] == target_row["family"]
    for f in range(len(fam_codes)):
        assert fam[f] == pytest.approx(float((V[row_family == f] @ q).max()), abs=1e-5)


# ---------- lexical ----------

def test_occupation_doc():
    occ = {"title": "Brick Mason", "family_title": "Bricklayers", "description": ""}
    assert lexical.occupation_doc(occ) == "Brick Mason Bricklayers"


def test_bm25_family_max_and_zero_families_do_not_rank():
    docs = ["brick mason bricklayers", "stone setter bricklayers", "tailor dress maker", "farm labourer"]
    bm = lexical.BM25Family(docs, [0, 0, 1, 2], n_families=4, k1=1.5, b=0.75)
    q = normalize.tokens("tailor")
    doc_scores = bm.doc_scores(q)
    assert doc_scores.shape == (4,)
    fam = bm.scores(q)
    assert fam.shape == (4,)
    assert fam[1] > 0 and fam[0] == 0 and fam[2] == 0 and fam[3] == 0
    assert fam[1] == pytest.approx(doc_scores[2])
    assert fuse.ranks(fam, positive_only=True) == {1: 1}
    fused = fuse.fuse(None, fam)
    assert [f for f, _ in fused] == [1]
    np.testing.assert_array_equal(bm.scores([]), np.zeros(4))
    np.testing.assert_array_equal(bm.doc_scores([]), np.zeros(4))


def test_bm25_family_on_fixture_records(fixture_data_root):
    occs = _jsonl(fixture_data_root / "data" / "processed" / "occupations.jsonl")
    fam_codes = sorted({o["family_code"] for o in occs})
    bm = lexical.BM25Family([lexical.occupation_doc(o) for o in occs],
                            [fam_codes.index(o["family_code"]) for o in occs],
                            n_families=len(fam_codes), k1=1.5, b=0.75)
    fam = bm.scores(normalize.tokens("brick mason"))
    assert fam_codes[int(np.argmax(fam))] == "9001"
    assert (fam >= 0).all()


# ---------- fuse ----------

def test_rrf_hand_example():
    d = np.array([0.9, 0.5, 0.1])   # dense ranks: 0 -> 1, 1 -> 2, 2 -> 3
    b = np.array([0.0, 2.0, 1.0])   # bm25 ranks (positive only): 1 -> 1, 2 -> 2
    out = dict(fuse.fuse(d, b, 1.0, 0.5))
    assert out[0] == pytest.approx(1 / 61)
    assert out[1] == pytest.approx(1 / 62 + 0.5 / 61)
    assert out[2] == pytest.approx(1 / 63 + 0.5 / 62)
    order = [f for f, _ in fuse.fuse(d, b, 1.0, 0.5)]
    assert order == [1, 2, 0]
    zero_bm25 = dict(fuse.fuse(d, b, 1.0, 0.0))
    assert [f for f, _ in sorted(zero_bm25.items(), key=lambda kv: -kv[1])] == [0, 1, 2]


def test_fuse_parameters_rrf_k_and_top_n():
    d = np.array([0.9, 0.5, 0.1])
    out = dict(fuse.fuse(d, None, 1.0, 0.5, rrf_k=10, top_n=2))
    assert out == pytest.approx({0: 1 / 11, 1: 1 / 12})
    assert fuse.fuse(None, None) == []


def test_ranks_top_n():
    scores = np.arange(100, dtype=np.float32)
    rk = fuse.ranks(scores)
    assert len(rk) == 50 and rk[99] == 1 and rk[50] == 50


def test_state_all_five():
    d = np.array([0.2, 0.4])
    assert fuse.state(False, d, 0.3) == "empty"
    assert fuse.state(True, None, 0.3, model_loading=True) == "loading"
    assert fuse.state(True, None, 0.3) == "degraded"
    assert fuse.state(True, d, 0.5) == "low"
    assert fuse.state(True, d, 0.3) == "ok"
    assert fuse.state(True, d, 0.0) == "ok"


def test_t_low_from_dev_known_list():
    assert fuse.t_low_from_dev(list(range(1, 101))) == pytest.approx(5.95)
    assert fuse.t_low_from_dev([0.5, 0.6, 0.7, 0.8, 0.9]) == pytest.approx(0.52)


def test_wilson_38_of_60():
    low, high = fuse.wilson(38, 60)
    assert low == pytest.approx(0.507, abs=0.001)
    assert high == pytest.approx(0.744, abs=0.001)
    assert fuse.wilson(0, 0) == (0.0, 0.0)
