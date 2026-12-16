"""Evaluation harness on the fixture index: known answers give the expected Hit@k; stored vectors only."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from app.embed.base import cache_key, normalize_rows
from app.settings import get_settings, reset_settings
from evalkit import calibrate, metrics, report, systems

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


@pytest.fixture
def root(tmp_path, monkeypatch) -> Path:
    """A writable copy of tests/fixtures with no eval sets and no stored queries."""
    dst = tmp_path / "root"
    shutil.copytree(FIXTURES, dst, ignore=shutil.ignore_patterns("make_fixture.py", "__pycache__"))
    for name in ("query_meta.jsonl", "query_vectors.f16.npy"):
        (dst / "eval" / name).unlink()
    monkeypatch.setenv("NCO_DATA_ROOT", str(dst))
    reset_settings()
    return dst


def _index_rows(root: Path) -> tuple[np.ndarray, list[dict]]:
    V = np.load(root / "index" / "vectors.f16.npy").astype(np.float32)
    return V, _jsonl(root / "index" / "vector_meta.jsonl")


def _row(meta: list[dict], target: str, view: str) -> int:
    return next(m["row"] for m in meta if m["target"] == target and m["view"] == view)


def _store_queries(root: Path, items: list[tuple[str, np.ndarray]]) -> None:
    """Write eval/query_meta.jsonl + query_vectors.f16.npy for (text, vector) pairs."""
    q_instr = get_settings().q_instr
    vecs = normalize_rows(np.stack([v for _, v in items]))
    np.save(root / "eval" / "query_vectors.f16.npy", vecs.astype(np.float16))
    _write_jsonl(root / "eval" / "query_meta.jsonl",
                 [{"row": i, "key": cache_key(t, q_instr), "text": t, "instruction": q_instr, "set": "test"}
                  for i, (t, _) in enumerate(items)])


def _known_set(root: Path) -> list[dict]:
    """Three queries with known dense answers on the fixture index.

    a: vector of 9003.0200's title row, gold 9003 -> Dense Hit@1.
    b: 0.8 * title of 9004.0100 + 0.6 * title of 9005.0100, gold 9005 -> Dense miss@1, hit@5.
    c: minus the mean of family 9002's rows, gold 9002 -> 9002 ranks last of 6: miss@5.
    """
    V, meta = _index_rows(root)
    rows_9002 = [m["row"] for m in meta if m["family"] == "9002"]
    items = [
        ("query a", V[_row(meta, "9003.0200", "title")]),
        ("query b", 0.8 * V[_row(meta, "9004.0100", "title")] + 0.6 * V[_row(meta, "9005.0100", "title")]),
        ("query c", -V[rows_9002].mean(axis=0)),
    ]
    _store_queries(root, items)
    return [{"id": "t-1", "set": "e2", "split": "test", "text": "query a", "script": "latin", "gold_family": "9003"},
            {"id": "t-2", "set": "e2", "split": "test", "text": "query b", "script": "latin", "gold_family": "9005"},
            {"id": "t-3", "set": "e2", "split": "test", "text": "query c", "script": "latin", "gold_family": "9002"}]


# ---------- metrics ----------

def test_hit_metrics_and_wilson():
    m = metrics.hit_metrics([["1", "2"], ["2", "1"], ["3"], []], ["1", "1", "1", "1"])
    assert m["n"] == 4
    assert (m["hit1"]["hits"], m["hit5"]["hits"]) == (1, 2)
    assert m["hit1"]["rate"] == 0.25 and m["hit5"]["rate"] == 0.5
    low, high = m["hit5"]["wilson"]
    assert 0.0 < low < 0.5 < high < 1.0
    assert metrics.proportion(0, 0) == {"hits": 0, "n": 0, "rate": 0.0, "wilson": [0.0, 0.0]}


def test_hit_at_counts_only_top_k():
    ranked = ["a", "b", "c", "d", "e", "f"]
    assert metrics.hit_at(ranked, "e", 5) and not metrics.hit_at(ranked, "f", 5)
    assert metrics.hit_at(ranked, "a", 1) and not metrics.hit_at(ranked, "b", 1)


# ---------- systems ----------

def test_known_answers_dense_hit_at_k(root):
    queries = _known_set(root)
    settings = get_settings()
    results = systems.run_set(systems.load_index(settings), systems.QueryVectors.load(root), queries, settings)
    by_id = {r.id: r for r in results}
    assert by_id["t-1"].ranked["dense"][0] == "9003"
    assert by_id["t-2"].ranked["dense"][:2] == ["9004", "9005"]
    assert by_id["t-3"].ranked["dense"][-1] == "9002"
    m = metrics.hit_metrics([r.ranked["dense"] for r in results], [r.gold for r in results])
    assert (m["hit1"]["hits"], m["hit5"]["hits"], m["n"]) == (1, 2, 3)


def test_bm25_and_full_use_the_occupation_documents(root):
    items = [("Garment Stitcher", np.ones(64, dtype=np.float32))]
    _store_queries(root, items)
    settings = get_settings()
    index = systems.load_index(settings)
    (r,) = systems.run_set(index, systems.QueryVectors.load(root),
                           [{"id": "x", "text": "Garment Stitcher", "gold_family": "9002"}], settings)
    assert r.ranked["bm25"] == ["9002"]  # zero scores do not rank
    assert set(r.ranked["full"][:len(r.ranked["dense"])]) == set(r.ranked["dense"])
    assert "9002" in r.ranked["full"][:2]


def test_e1_mask_hides_hindi_rows(root):
    V, meta = _index_rows(root)
    hi_row = _row(meta, "9001", "hi")
    _store_queries(root, [("hindi query", V[hi_row])])
    settings = get_settings()
    index = systems.load_index(settings)
    qv = systems.QueryVectors.load(root)
    q = [{"id": "h", "text": "hindi query", "gold_family": "9001"}]
    (shipped,) = systems.run_set(index, qv, q, settings)
    (hidden,) = systems.run_set(index, qv, q, settings, hide_hindi=True)
    assert shipped.ranked["dense"][0] == "9001" and shipped.best_dense > 0.99
    assert hidden.best_dense < 0.9


def test_missing_stored_vector_raises(root):
    _store_queries(root, [("query a", np.ones(64, dtype=np.float32))])
    settings = get_settings()
    qv = systems.QueryVectors.load(root)
    with pytest.raises(systems.MissingVectorError):
        qv.get("never stored", settings.q_instr)
    with pytest.raises(systems.MissingVectorError):
        systems.run_set(systems.load_index(settings), qv,
                        [{"id": "m", "text": "never stored", "gold_family": "9001"}], settings)


# ---------- calibrate ----------

def test_calibrate_writes_thresholds(root):
    queries = _known_set(root)
    _write_jsonl(root / "eval" / "gate.jsonl", [dict(q, set="gate", split="dev") for q in queries])
    assert calibrate.main() == 0
    out = json.loads((root / "config" / "thresholds.json").read_text(encoding="utf-8"))
    assert out["calibrated"] is True and out["n_dev"] == 2  # query c's gold is not in the dense top 5
    settings = get_settings()
    results = systems.run_set(systems.load_index(settings), systems.QueryVectors.load(root), queries[:2], settings)
    assert out["T_low"] == pytest.approx(np.percentile([r.best_dense for r in results], 5))


def test_calibrate_fails_without_dev_queries(root):
    assert calibrate.main() == 1


# ---------- report ----------

def test_report_order_not_run_and_determinism(root):
    queries = _known_set(root)
    _write_jsonl(root / "eval" / "e2.jsonl", queries)
    _write_jsonl(root / "eval" / "gate.jsonl", [{"id": "g-1", "set": "gate", "split": "dev", "text": "unstored",
                                                 "script": "latin", "gold_family": "9001"}])
    assert report.main() == 0
    md = (root / "reports" / "eval.md").read_text(encoding="utf-8")
    data = json.loads((root / "reports" / "eval.json").read_text(encoding="utf-8"))
    failures = (root / "reports" / "failures.md").read_text(encoding="utf-8")

    heads = [md.index("## E3"), md.index("## E2 test"), md.index("## E1"), md.index("## Gate")]
    assert heads == sorted(heads)
    assert report.E1_SENTENCE in md
    assert "smoke set, written by us, not evidence" in md
    assert data["sets"]["e3"]["status"] == "not run" and "e3.jsonl not present" in data["sets"]["e3"]["reason"]
    assert data["sets"]["e1"]["status"] == "not run"
    assert data["sets"]["gate"]["status"] == "not run" and "no stored vector" in data["sets"]["gate"]["reason"]
    e2 = data["sets"]["e2_test"]
    assert e2["status"] == "run" and e2["n"] == 3
    assert e2["systems"]["dense"]["hit1"]["hits"] == 1 and e2["systems"]["dense"]["hit5"]["hits"] == 2
    assert "| Cause |" in failures and "E2 test" in failures and "t-1 |" not in failures

    before = {p.name: p.read_bytes() for p in (root / "reports").iterdir()}
    assert report.main() == 0
    after = {p.name: p.read_bytes() for p in (root / "reports").iterdir()}
    assert before == after


def test_report_e3_confidence_and_agreement(root):
    queries = [dict(q, set="e3", id=q["id"].replace("t", "e3")) for q in _known_set(root)]
    _write_jsonl(root / "eval" / "e3.jsonl", queries)
    (root / "eval" / "e3_labels_a.csv").write_text("id,family_code\ne3-1,9003\ne3-2,9005\n", encoding="utf-8")
    (root / "eval" / "e3_labels_b.csv").write_text("id,family_code\ne3-1,9003\ne3-2,9004\n", encoding="utf-8")
    settings = get_settings()
    best = sorted(r.best_dense for r in systems.run_set(systems.load_index(settings),
                                                         systems.QueryVectors.load(root), queries, settings))
    t_low = (best[0] + best[1]) / 2  # exactly one query below the threshold
    (root / "config" / "thresholds.json").write_text(
        json.dumps({"calibrated": True, "T_low": t_low, "n_dev": 2}) + "\n", encoding="utf-8")
    reset_settings()
    assert report.main() == 0
    e3 = json.loads((root / "reports" / "eval.json").read_text(encoding="utf-8"))["sets"]["e3"]
    assert e3["agreement"]["hits"] == 1 and e3["agreement"]["n"] == 2
    conf = e3["confidence"]
    assert conf["share_ok"]["hits"] == 2 and conf["ok"]["n"] == 2 and conf["low"]["n"] == 1
    assert conf["ok"]["n"] + conf["low"]["n"] == e3["n"]
    md = (root / "reports" / "eval.md").read_text(encoding="utf-8")
    assert "Share of E3 in `ok`" in md and "Label agreement" in md
    assert "E3." in (root / "reports" / "failures.md").read_text(encoding="utf-8")
