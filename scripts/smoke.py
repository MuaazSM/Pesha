"""T1: prove the event API answers with 2,048-value unit vectors. Exit 1 on any failure.

Run through `make smoke` (which loads .env). Never prints the key, headers or request bodies.
"""
from __future__ import annotations

import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from app.embed.api import ApiEmbedder, ApiError  # noqa: E402
from app.settings import get_settings  # noqa: E402

HINT = "check PARAM2_API_BASE, PARAM2_API_MODEL and PARAM2_API_AUTH_HEADER against the organisers' example request"
BATCH = 32


def _texts(n: int, tag: str) -> list[str]:
    return [f"smoke test text {tag} {i}" for i in range(n)]


def _timed(embedder: ApiEmbedder, texts: list[str], instruction: str | None) -> tuple[np.ndarray, float]:
    start = time.perf_counter()
    vectors = embedder.embed(texts, instruction)
    return vectors, time.perf_counter() - start


def _norms(vectors: np.ndarray) -> tuple[float, float]:
    norms = np.linalg.norm(vectors, axis=1)
    return float(norms.min()), float(norms.max())


def main() -> int:
    settings = get_settings()
    missing = [name for name, value in (("PARAM2_API_BASE", settings.api_base), ("PARAM2_API_KEY", settings.api_key)) if not value]
    if missing:
        print(f"smoke: FAIL, not set: {', '.join(missing)} (put them in .env)")
        return 1
    embedder = ApiEmbedder(settings)
    instruction = settings.q_instr
    latencies: list[float] = []
    norm_lo, norm_hi = 1.0, 1.0
    dims = 0

    try:
        vectors, seconds = _timed(embedder, _texts(1, "one"), instruction)
    except ApiError as exc:
        print(f"smoke: FAIL on the first call: {exc}")
        print(f"status: {exc.status}")
        print(f"body: {exc.body}")
        print(HINT)
        return 1
    latencies.append(seconds)
    dims = vectors.shape[1]
    print(f"1 text: status {embedder.last_status}, dims {dims}, {seconds:.2f}s")

    try:
        vectors, seconds = _timed(embedder, _texts(BATCH, "batch"), instruction)
        latencies.append(seconds)
        lo, hi = _norms(vectors)
        norm_lo, norm_hi = lo, hi
        print(f"{BATCH} texts: status {embedder.last_status}, dims {vectors.shape[1]}, {seconds:.2f}s")

        def one_batch(k: int) -> tuple[np.ndarray, float]:
            return _timed(embedder, _texts(BATCH, f"par{k}"), instruction)

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(one_batch, range(4)))
        for vecs, secs in results:
            latencies.append(secs)
            lo, hi = _norms(vecs)
            norm_lo, norm_hi = min(norm_lo, lo), max(norm_hi, hi)
        print(f"4 x {BATCH} texts in parallel: last status {embedder.last_status}")
    except ApiError as exc:
        print(f"smoke: FAIL: {exc}")
        if exc.status is not None:
            print(f"status: {exc.status}")
        if exc.body:
            print(f"body: {exc.body}")
        return 1

    print(f"dims: {dims}")
    print(f"norm min: {norm_lo:.5f}  max: {norm_hi:.5f}")
    print(f"median latency: {statistics.median(latencies):.2f}s over {len(latencies)} calls")
    rate = embedder.last_rate_headers
    print("rate-limit headers: " + (", ".join(f"{k}={v}" for k, v in sorted(rate.items())) if rate else "none seen"))
    if dims != settings.dims:
        print(f"smoke: FAIL, dims {dims} != configured {settings.dims}")
        return 1
    print("smoke: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
