"""C3 with a stub embedder: no network, key or weights. Uses a copy of the fixture eval folder."""
from __future__ import annotations

import dataclasses
import shutil

import numpy as np

from app.embed.base import cache_key
from app.settings import get_settings
from pipeline.build_records import read_jsonl, write_jsonl
from pipeline.embed_queries import load_store, run, vectors_for


def make_settings(tmp_path):
    (tmp_path / "eval").mkdir()
    rows = [{"id": f"gate-{i:02d}", "set": "gate", "split": "dev", "text": text, "script": "latin",
             "gold_family": "", "subset": "english"}
            for i, text in enumerate(["watchman", "Press   wala", "maid"])]
    write_jsonl(tmp_path / "eval" / "gate.jsonl", rows)
    write_jsonl(tmp_path / "eval" / "demo.jsonl", [{"id": "demo-01", "set": "demo", "text": "watchman"}])
    return dataclasses.replace(get_settings(), data_root=tmp_path, batch=2)


def test_rerun_embeds_nothing_new(tmp_path, stub_embedder):
    settings = make_settings(tmp_path)
    notes: list[str] = []
    first = run(settings, stub_embedder, ["gate", "e1", "demo"], settings.q_instr, say=notes.append)
    assert first == {"new": 3, "stored": 3}  # "watchman" in demo repeats gate: one row
    assert any("e1.jsonl does not exist" in n for n in notes)
    stub_embedder.calls.clear()
    before = np.load(tmp_path / "eval" / "query_vectors.f16.npy")
    second = run(settings, stub_embedder, ["gate", "demo"], settings.q_instr, say=notes.append)
    assert second == {"new": 0, "stored": 3}
    assert stub_embedder.calls == []
    assert np.array_equal(before, np.load(tmp_path / "eval" / "query_vectors.f16.npy"))


def test_store_rows_and_keys_include_the_instruction(tmp_path, stub_embedder):
    settings = make_settings(tmp_path)
    run(settings, stub_embedder, ["gate"], settings.q_instr, say=lambda _m: None)
    run(settings, stub_embedder, ["gate"], settings.q_instr_alt, say=lambda _m: None)
    vectors, meta = load_store(settings)
    assert len(meta) == len(vectors) == 6
    assert [m["row"] for m in meta] == list(range(6))
    assert set(m["instruction"] for m in meta) == {settings.q_instr, settings.q_instr_alt}
    assert len({m["key"] for m in meta}) == 6
    assert all(m["set"] == "gate" for m in meta)
    assert meta[0]["key"] == cache_key("watchman", settings.q_instr)
    assert meta[0]["key"] != cache_key("watchman", settings.q_instr_alt)
    assert [m["text"] for m in meta][1] == "Press wala"  # whitespace collapsed before embedding
    assert vectors.dtype == np.float16
    assert read_jsonl(tmp_path / "eval" / "query_meta.jsonl") == meta


def test_vectors_for_reads_the_matching_instruction(tmp_path, stub_embedder):
    settings = make_settings(tmp_path)
    run(settings, stub_embedder, ["gate"], settings.q_instr, say=lambda _m: None)
    got = vectors_for(settings, ["Maid"], settings.q_instr)
    assert got.shape == (1, settings.dims) and abs(float(np.linalg.norm(got[0])) - 1.0) < 0.01
    try:
        vectors_for(settings, ["maid"], settings.q_instr_alt)
    except KeyError:
        pass
    else:
        raise AssertionError("a vector stored under another instruction must not be found")
