"""Scaffold checks: settings load, fixture shapes match their metadata, cache_key is canonical."""
from __future__ import annotations

import json

import numpy as np

from app.embed.base import cache_key, normalize_rows
from app.settings import get_settings


def _jsonl(path):
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def test_settings_load(fixture_data_root):
    s = get_settings()
    assert s.data_root == fixture_data_root
    assert s.embed_backend == "api"
    assert s.api_auth_header == "Authorization"
    assert s.api_key == ""
    assert s.t_low == 0.1 and s.calibrated is True
    assert s.rrf_k == 60 and s.k_families == 5 and s.max_query_chars == 500
    assert s.q_instr and s.q_instr_alt
    assert "api_key=" not in repr(s)


def test_settings_env(monkeypatch):
    from app.settings import reset_settings
    monkeypatch.setenv("EMBED_BACKEND", "cache")
    monkeypatch.setenv("TRUST_PROXY", "1")
    reset_settings()
    s = get_settings()
    assert s.embed_backend == "cache" and s.trust_proxy is True


def test_fixture_index_shapes(fixture_data_root):
    vectors = np.load(fixture_data_root / "index" / "vectors.f16.npy")
    meta = _jsonl(fixture_data_root / "index" / "vector_meta.jsonl")
    texts = _jsonl(fixture_data_root / "index" / "texts.jsonl")
    assert vectors.dtype == np.float16
    assert vectors.shape == (len(meta), get_settings().dims) == (len(texts), 64)
    assert [m["row"] for m in meta] == list(range(len(meta)))
    assert [m["text_sha1"] for m in meta] == [t["text_sha1"] for t in texts]
    norms = np.linalg.norm(vectors.astype(np.float32), axis=1)
    assert np.all(np.abs(norms - 1) < 0.01)
    hi = [m for m in meta if m["view"] == "hi"]
    assert len(hi) == 1 and hi[0]["target"] == "9001" and hi[0]["in_eval"] is False
    assert sum(m["view"] == "title" for m in meta) == 30
    assert sum(m["view"] == "family" for m in meta) == 6


def test_fixture_records(fixture_data_root):
    occ = _jsonl(fixture_data_root / "data" / "processed" / "occupations.jsonl")
    fam = _jsonl(fixture_data_root / "data" / "processed" / "families.jsonl")
    assert len(occ) == 30 and len(fam) == 6
    assert occ[0]["code"] == "9001.0100" and occ[-1]["code"] == "9006.0500"
    assert [f["code"] for f in fam] == ["9001", "9002", "9003", "9004", "9005", "9006"]


def test_fixture_query_cache(fixture_data_root):
    qmeta = _jsonl(fixture_data_root / "eval" / "query_meta.jsonl")
    qvec = np.load(fixture_data_root / "eval" / "query_vectors.f16.npy")
    assert qvec.shape == (1, 64) and len(qmeta) == 1
    assert qmeta[0]["key"] == cache_key("cached fixture query", get_settings().q_instr)


def test_cache_key_canonical():
    instr = "Retrieve text based on user query."
    key = cache_key("Press Wala", instr)
    assert key == cache_key("press wala", instr)
    assert key == cache_key("  press   WALA \n", instr)
    assert key != cache_key("press wala", None)
    assert len(key) == 40 and key == cache_key("Press Wala", instr)


def test_normalize_rows():
    x = normalize_rows(np.array([[3.0, 4.0], [0.0, 0.0]]))
    assert x.dtype == np.float32
    assert np.allclose(x[0], [0.6, 0.8]) and np.allclose(x[1], [0.0, 0.0])


def test_stub_embedder(stub_embedder):
    v = stub_embedder.embed(["occ:9003.0200", "anything"], None)
    assert v.shape == (2, 64)
    assert float(v[0] @ stub_embedder.title_vectors["9003.0200"]) > 0.9
    assert np.allclose(v[1], stub_embedder.embed(["anything"], None)[0])
