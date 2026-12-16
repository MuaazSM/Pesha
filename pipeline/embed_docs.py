"""C1: embed every view text once (PRD 9.1), keyed by text SHA-1, and write the vector index.

Texts that already have a vector (in vectors.f16.npy or in the crash-recovery file _partial.npz) are never
embedded again, so a later description parse only adds rows. Documents are embedded with no instruction.
"""
from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from pathlib import Path

import numpy as np

from app.embed.base import Embedder
from app.settings import Settings, get_settings
from pipeline.build_records import read_jsonl, write_jsonl

NORM_TOLERANCE = 0.01
PARTIAL_NAME = "_partial.npz"


def index_dir(settings: Settings) -> Path:
    return settings.data_root / "index"


def load_final(directory: Path) -> dict[str, np.ndarray]:
    """sha1 -> float16 vector from the files of an earlier run (empty if there are none)."""
    vectors_path, meta_path = directory / "vectors.f16.npy", directory / "vector_meta.jsonl"
    if not (vectors_path.exists() and meta_path.exists()):
        return {}
    vectors = np.load(vectors_path)
    meta = read_jsonl(meta_path)
    if len(meta) != len(vectors):
        raise SystemExit(f"{vectors_path.name} has {len(vectors)} rows but {meta_path.name} has {len(meta)}")
    return {m["text_sha1"]: vectors[m["row"]] for m in meta}


def load_partial(path: Path) -> dict[str, np.ndarray]:
    if not path.exists():
        return {}
    with np.load(path) as data:
        return dict(zip((str(s) for s in data["sha1"]), data["vectors"]))


def save_partial(path: Path, found: dict[str, np.ndarray], dims: int) -> None:
    keys = sorted(found)
    vectors = np.stack([found[k] for k in keys]) if keys else np.zeros((0, dims), dtype=np.float16)
    temp = path.with_name(path.stem + ".tmp.npz")
    np.savez(temp, sha1=np.array(keys, dtype="U40"), vectors=vectors.astype(np.float16))
    os.replace(temp, path)


def check_norms(vectors: np.ndarray) -> None:
    norms = np.linalg.norm(vectors.astype(np.float32), axis=1)
    if np.any(np.abs(norms - 1.0) > NORM_TOLERANCE):
        raise SystemExit(f"vector norms outside 1 +/- {NORM_TOLERANCE} (min {norms.min():.4f}, max {norms.max():.4f})")


def pending_texts(rows: list[dict], have: set[str]) -> list[tuple[str, str]]:
    """Unique (sha1, text) pairs with no vector yet, shortest first (so batches have even length)."""
    todo: dict[str, str] = {}
    for row in rows:
        if row["text_sha1"] not in have:
            todo.setdefault(row["text_sha1"], row["text"])
    return sorted(todo.items(), key=lambda item: (len(item[1]), item[0]))


def batches(items: list[tuple[str, str]], size: int) -> list[list[tuple[str, str]]]:
    return [items[i:i + size] for i in range(0, len(items), size)]


def embed_batch(embedder: Embedder, batch: list[tuple[str, str]]) -> np.ndarray:
    vectors = embedder.embed([text for _, text in batch], None)
    if vectors.shape[0] != len(batch):
        raise SystemExit(f"embedder returned {vectors.shape[0]} vectors for {len(batch)} texts")
    check_norms(vectors)
    return vectors.astype(np.float16)


def embed_missing(embedder: Embedder, todo: list[tuple[str, str]], settings: Settings,
                  found: dict[str, np.ndarray], partial_path: Path) -> None:
    """Embed `todo` with `settings.concurrency` requests in flight; save _partial.npz after each batch."""
    queue = batches(todo, max(1, int(settings.batch)))
    workers = max(1, int(settings.concurrency))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        running: dict[Future, list[tuple[str, str]]] = {}
        try:
            while queue or running:
                while queue and len(running) < workers:
                    batch = queue.pop(0)
                    running[pool.submit(embed_batch, embedder, batch)] = batch
                done, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in done:
                    batch = running.pop(future)
                    vectors = future.result()
                    for (sha, _), vector in zip(batch, vectors):
                        found[sha] = vector
                    save_partial(partial_path, found, int(settings.dims))
        except BaseException:
            for future in running:
                future.cancel()
            raise


def meta_rows(rows: list[dict]) -> list[dict]:
    out = []
    for i, row in enumerate(rows):
        out.append({"row": i, **{k: v for k, v in row.items() if k != "text"}})
    return out


def write_index(directory: Path, rows: list[dict], found: dict[str, np.ndarray]) -> None:
    matrix = np.stack([found[row["text_sha1"]] for row in rows]).astype(np.float16)
    if matrix.shape[0] != len(rows):
        raise SystemExit(f"row count {matrix.shape[0]} != text count {len(rows)}")
    check_norms(matrix)
    np.save(directory / "vectors.f16.npy", matrix)
    write_jsonl(directory / "vector_meta.jsonl", meta_rows(rows))


def run(settings: Settings, embedder: Embedder) -> dict[str, float]:
    started = time.monotonic()
    directory = index_dir(settings)
    rows = read_jsonl(directory / "texts.jsonl")
    old = load_final(directory)
    partial_path = directory / PARTIAL_NAME
    wanted = {row["text_sha1"] for row in rows}
    found = {sha: vec for sha, vec in load_partial(partial_path).items() if sha in wanted}
    found.update({sha: vec for sha, vec in old.items() if sha in wanted})
    reused = len({sha for sha in wanted if sha in old})
    todo = pending_texts(rows, set(found))
    resumed = len(wanted) - len(todo) - reused
    embed_missing(embedder, todo, settings, found, partial_path)
    write_index(directory, rows, found)
    partial_path.unlink(missing_ok=True)
    return {"new": len(todo) + resumed, "reused": reused, "total": len(rows), "seconds": time.monotonic() - started}


def main() -> int:
    from app.embed.api import ApiEmbedder  # the only model access (C1)

    settings = get_settings()
    result = run(settings, ApiEmbedder(settings))
    print(f"new {result['new']}  reused {result['reused']}  total {result['total']}  seconds {result['seconds']:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
