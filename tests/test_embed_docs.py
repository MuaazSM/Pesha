"""C1 incremental embedding with a stub embedder: no network, key or weights."""
from __future__ import annotations

import dataclasses

import numpy as np

from app.settings import get_settings
from pipeline.build_records import read_jsonl, write_jsonl
from pipeline.build_texts import text_row
from pipeline.embed_docs import PARTIAL_NAME, run


def make_rows(n: int) -> list[dict]:
    return [text_row(f"Title {'x' * (i % 7)} {i}. Family.", "occupation", f"9{i:03d}.0100", f"9{i:03d}", "title", True)
            for i in range(n)]


def setup_root(tmp_path, monkeypatch, rows):
    monkeypatch.setenv("NCO_DATA_ROOT", str(tmp_path))
    from app.settings import reset_settings
    reset_settings()
    (tmp_path / "config").mkdir()
    source = get_settings()  # falls back to the repository config.toml
    settings = dataclasses.replace(source, data_root=tmp_path, batch=4, concurrency=2)
    write_jsonl(tmp_path / "index" / "texts.jsonl", rows)
    return settings


def test_second_run_embeds_only_the_added_text(tmp_path, monkeypatch, stub_embedder):
    rows = make_rows(10)
    settings = setup_root(tmp_path, monkeypatch, rows)
    first = run(settings, stub_embedder)
    assert (first["new"], first["reused"], first["total"]) == (10, 0, 10)
    assert sorted(len(c[0]) for c in stub_embedder.calls) == [2, 4, 4]
    assert all(instruction is None for _, instruction in stub_embedder.calls)
    before = np.load(tmp_path / "index" / "vectors.f16.npy")
    assert not (tmp_path / "index" / PARTIAL_NAME).exists()

    stub_embedder.calls.clear()
    added = text_row("Brand new title. Family.", "occupation", "9500.0100", "9500", "title", True)
    new_rows = rows[:5] + [added] + rows[5:]
    write_jsonl(tmp_path / "index" / "texts.jsonl", new_rows)
    second = run(settings, stub_embedder)
    assert (second["new"], second["reused"], second["total"]) == (1, 10, 11)
    assert [text for call in stub_embedder.calls for text in call[0]] == ["Brand new title. Family."]

    after = np.load(tmp_path / "index" / "vectors.f16.npy")
    meta = read_jsonl(tmp_path / "index" / "vector_meta.jsonl")
    assert after.dtype == np.float16 and after.shape[0] == 11
    assert [m["text_sha1"] for m in meta] == [r["text_sha1"] for r in new_rows]
    assert [m["row"] for m in meta] == list(range(11))
    assert all("text" not in m for m in meta)
    assert np.array_equal(after[:5], before[:5]) and np.array_equal(after[6:], before[5:])
    assert np.all(np.abs(np.linalg.norm(after.astype(np.float32), axis=1) - 1) < 0.01)


def test_crash_resumes_from_partial(tmp_path, monkeypatch, stub_embedder):
    rows = make_rows(9)
    settings = setup_root(tmp_path, monkeypatch, rows)

    class Failing:
        source = "stub"

        def __init__(self):
            self.n = 0

        def embed(self, texts, instruction):
            self.n += 1
            if self.n > 1:
                raise RuntimeError("boom")
            return stub_embedder.embed(texts, instruction)

    flaky = Failing()
    try:
        run(dataclasses.replace(settings, concurrency=1), flaky)
    except RuntimeError:
        pass
    assert (tmp_path / "index" / PARTIAL_NAME).exists()
    assert not (tmp_path / "index" / "vectors.f16.npy").exists()

    stub_embedder.calls.clear()
    result = run(settings, stub_embedder)
    assert result["total"] == 9
    assert sum(len(c[0]) for c in stub_embedder.calls) == 5
    assert not (tmp_path / "index" / PARTIAL_NAME).exists()
