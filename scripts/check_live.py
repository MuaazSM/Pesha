"""Check a running server (IMPLEMENTATION.md I9). Exit 1 on any failure.

SERVICE_URL (default http://localhost:7860) names the server. Sends exactly one never-seen query, so it spends one
call of the shared key; never prints the key, headers or request bodies. Writes reports/live_timing.json.
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_URL = "http://localhost:7860"
NEVER_SEEN_PREFIX = "kapde silne ka kaam"
CHIP_IDS = ("gate-07", "gate-08", "gate-11", "gate-17", "gate-18", "gate-29")  # the six gate example chips (web/lib/examples.ts)
TIMEOUT_S = 30.0


def chip_queries(root: Path = ROOT) -> list[str]:
    wanted = set(CHIP_IDS)
    found: dict[str, str] = {}
    with (root / "eval" / "gate.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            if row["id"] in wanted:
                found[row["id"]] = row["text"]
    missing = [i for i in CHIP_IDS if i not in found]
    if missing:
        raise RuntimeError(f"eval/gate.jsonl lacks {', '.join(missing)}")
    return [found[i] for i in CHIP_IDS]


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(fraction * (len(ordered) - 1))))]


def summarize(times_ms: list[float], url: str) -> dict:
    return {
        "host": urlparse(url).netloc,
        "n": len(times_ms),
        "median_ms": round(statistics.median(times_ms)),
        "p90_ms": round(percentile(times_ms, 0.9)),
        "times_ms": [round(t) for t in times_ms],
    }


class Checker:
    def __init__(self, client: httpx.Client):
        self.client = client
        self.failures: list[str] = []

    def check(self, ok: bool, label: str, detail: str = "") -> bool:
        print(f"{'ok  ' if ok else 'FAIL'} {label}" + (f" ({detail})" if detail else ""))
        if not ok:
            self.failures.append(label)
        return ok

    def search(self, query: str) -> tuple[dict | None, float]:
        start = time.perf_counter()
        try:
            resp = self.client.post("/api/search", json={"q": query, "compare": False})
        except httpx.HTTPError as exc:
            self.check(False, f"search request '{query}'", type(exc).__name__)
            return None, 0.0
        elapsed = (time.perf_counter() - start) * 1000
        if resp.status_code != 200:
            self.check(False, f"search '{query}'", f"status {resp.status_code}")
            return None, elapsed
        return resp.json(), elapsed

    def health(self) -> dict | None:
        try:
            resp = self.client.get("/api/health")
            data = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            self.check(False, "/api/health", type(exc).__name__)
            return None
        if not self.check(resp.status_code == 200 and data.get("status") == "ok", "/api/health", f"status {resp.status_code}"):
            return None
        print(f"     version={data.get('version')} embed_backend={data.get('embed_backend')} "
              f"api_key_present={data.get('api_key_present')}")
        return data

    def page(self, path: str) -> None:
        try:
            resp = self.client.get(path)
        except httpx.HTTPError as exc:
            self.check(False, f"GET {path}", type(exc).__name__)
            return
        is_html = "text/html" in resp.headers.get("content-type", "") and "<html" in resp.text[:2000].lower()
        self.check(resp.status_code == 200 and is_html, f"GET {path} is HTML", f"status {resp.status_code}")

    def never_seen(self) -> None:
        query = f"{NEVER_SEEN_PREFIX} {int(time.time())}"
        data, _ = self.search(query)
        if data is not None:
            self.check(data.get("embed_source") == "api" and len(data.get("results", [])) == 5,
                       "never-seen query answered by the API with five results",
                       f"embed_source={data.get('embed_source')} results={len(data.get('results', []))}")

    def cached(self, example: str) -> None:
        data, _ = self.search(example)
        if data is not None:
            self.check(data.get("embed_source") == "cache", "example query answered from the cache",
                       f"embed_source={data.get('embed_source')}")

    def chips(self, queries: list[str]) -> list[float]:
        times: list[float] = []
        for query in queries:
            data, elapsed = self.search(query)
            if data is None:
                continue
            total = data.get("timing_ms", {}).get("total")
            times.append(float(total) if isinstance(total, (int, float)) else elapsed)
            print(f"     chip '{query}': {times[-1]:.0f} ms, embed_source={data.get('embed_source')}")
        self.check(len(times) == len(queries), "all example chips answered", f"{len(times)}/{len(queries)}")
        return times


def run(base_url: str, client: httpx.Client | None = None, root: Path = ROOT, write: bool = True) -> int:
    base_url = base_url.rstrip("/")
    owned = client is None
    client = client or httpx.Client(base_url=base_url, timeout=TIMEOUT_S)
    try:
        checker = Checker(client)
        health = checker.health()
        if health is None:
            return 1
        checker.never_seen()
        checker.cached(str(health.get("example_query") or ""))
        checker.page("/")
        checker.page("/search/")
        times = checker.chips(chip_queries(root))
        if times and write:
            out = root / "reports" / "live_timing.json"
            out.write_text(json.dumps(summarize(times, base_url), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"wrote {out}")
        print("FAILED: " + "; ".join(checker.failures) if checker.failures else "all checks passed")
        return 1 if checker.failures else 0
    finally:
        if owned:
            client.close()


def main() -> int:
    return run(os.environ.get("SERVICE_URL", DEFAULT_URL).strip() or DEFAULT_URL)


if __name__ == "__main__":
    sys.exit(main())
