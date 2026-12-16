"""C3: embed evaluation and demo query texts (PRD 9.1) into the one query store.

The store is eval/query_vectors.f16.npy plus eval/query_meta.jsonl (App. A). It is both the evaluation input
and the run-time cache: a row is keyed by cache_key(text, instruction), so the same text under another
instruction is a different row. A text that already has a row is never embedded again.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Sequence

import numpy as np

from app.embed.base import Embedder, cache_key
from app.search.normalize import normalize
from app.settings import Settings, get_settings
from pipeline.build_records import read_jsonl, write_jsonl

SET_NAMES = ("gate", "e1", "e2", "e3", "s1", "s2", "demo")
NORM_TOLERANCE = 0.01
SAVE_EVERY_BATCHES = 4


def store_paths(settings: Settings) -> tuple[Path, Path]:
    folder = settings.data_root / "eval"
    return folder / "query_vectors.f16.npy", folder / "query_meta.jsonl"


def load_store(settings: Settings) -> tuple[np.ndarray, list[dict]]:
    """(float16 vectors, meta rows) of the stored queries; empty if nothing is stored yet."""
    vec_path, meta_path = store_paths(settings)
    if not (vec_path.exists() and meta_path.exists()):
        return np.zeros((0, int(settings.dims)), dtype=np.float16), []
    vectors, meta = np.load(vec_path), read_jsonl(meta_path)
    if len(meta) != len(vectors):
        raise SystemExit(f"{vec_path.name} has {len(vectors)} rows but {meta_path.name} has {len(meta)}")
    return vectors, meta


def save_store(settings: Settings, vectors: np.ndarray, meta: list[dict]) -> None:
    vec_path, meta_path = store_paths(settings)
    vec_path.parent.mkdir(parents=True, exist_ok=True)
    temp = vec_path.with_name(vec_path.stem + ".tmp.npy")
    np.save(temp, vectors.astype(np.float16))
    os.replace(temp, vec_path)
    write_jsonl(meta_path, meta)


def check_norms(vectors: np.ndarray) -> None:
    norms = np.linalg.norm(vectors.astype(np.float32), axis=1)
    if np.any(np.abs(norms - 1.0) > NORM_TOLERANCE):
        raise SystemExit(f"vector norms outside 1 +/- {NORM_TOLERANCE} (min {norms.min():.4f}, max {norms.max():.4f})")


def read_set(settings: Settings, name: str) -> list[dict] | None:
    path = settings.data_root / "eval" / f"{name}.jsonl"
    return read_jsonl(path) if path.exists() else None


def pending(items: Sequence[tuple[str, str]], instruction: str | None, have: set[str]) -> list[tuple[str, str, str]]:
    """Unique (key, text, set) for the (text, set) pairs with no stored row, in first-seen order."""
    todo: dict[str, tuple[str, str, str]] = {}
    for text, set_name in items:
        clean = normalize(text)
        key = cache_key(clean, instruction)
        if clean and key not in have and key not in todo:
            todo[key] = (key, clean, set_name)
    return list(todo.values())


def embed_new(settings: Settings, embedder: Embedder, items: Sequence[tuple[str, str]],
              instruction: str | None) -> dict[str, int]:
    """Embed every (text, set) pair not yet stored under `instruction` and append it to the store."""
    vectors, meta = load_store(settings)
    todo = pending(items, instruction, {m["key"] for m in meta})
    size = max(1, int(settings.batch))
    for number, start in enumerate(range(0, len(todo), size), start=1):
        batch = todo[start:start + size]
        new = embedder.embed([text for _, text, _ in batch], instruction)
        if new.shape != (len(batch), int(settings.dims)):
            raise SystemExit(f"embedder returned shape {tuple(new.shape)} for {len(batch)} texts")
        check_norms(new)
        vectors = np.vstack([vectors, new.astype(np.float16)])
        meta += [{"row": len(meta) + i, "key": key, "text": text, "instruction": instruction or "", "set": set_name}
                 for i, (key, text, set_name) in enumerate(batch)]
        if number % SAVE_EVERY_BATCHES == 0 or start + size >= len(todo):
            save_store(settings, vectors, meta)
    return {"new": len(todo), "stored": len(meta)}


def vectors_for(settings: Settings, texts: Sequence[str], instruction: str | None) -> np.ndarray:
    """Float32 vectors of `texts` under `instruction`, read from the store (KeyError if one is missing)."""
    vectors, meta = load_store(settings)
    rows = {m["key"]: m["row"] for m in meta}
    out = []
    for text in texts:
        key = cache_key(normalize(text), instruction)
        if key not in rows:
            raise KeyError(f"no stored vector for {text!r} under this instruction")
        out.append(vectors[rows[key]].astype(np.float32))
    return np.stack(out) if out else np.zeros((0, int(settings.dims)), dtype=np.float32)


def run(settings: Settings, embedder: Embedder, sets: Sequence[str], instruction: str | None,
        say=print) -> dict[str, int]:
    items: list[tuple[str, str]] = []
    for name in sets:
        rows = read_set(settings, name)
        if rows is None:
            say(f"note: eval/{name}.jsonl does not exist; skipped")
            continue
        items += [(row["text"], name) for row in rows]
        say(f"eval/{name}.jsonl: {len(rows)} texts")
    return embed_new(settings, embedder, items, instruction)


def parse_sets(value: str) -> list[str]:
    names = [part.strip() for part in value.split(",") if part.strip()]
    unknown = [n for n in names if n not in SET_NAMES]
    if unknown:
        raise argparse.ArgumentTypeError(f"unknown set(s) {unknown}; choose from {list(SET_NAMES)}")
    return names


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="C3: embed query texts into the query store")
    parser.add_argument("--sets", type=parse_sets, default=list(SET_NAMES))
    parser.add_argument("--instruction", default=None, help="default: q_instr from config/config.toml")
    args = parser.parse_args(argv)

    from app.embed.api import ApiEmbedder  # the only model access (C3)

    settings = get_settings()
    instruction = settings.q_instr if args.instruction is None else args.instruction
    result = run(settings, ApiEmbedder(settings), args.sets, instruction)
    print(f"new {result['new']}  stored {result['stored']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
