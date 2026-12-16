"""Write the results tables into README.md (IMPLEMENTATION.md I8). Exit 1 if a marker is missing.

EVAL block: reports/eval.md verbatim. LIVE block: median and p90 from reports/live_timing.json, when present.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL_MARKERS = ("<!-- EVAL:START -->", "<!-- EVAL:END -->")
LIVE_MARKERS = ("<!-- LIVE:START -->", "<!-- LIVE:END -->")


def replace_between(text: str, markers: tuple[str, str], body: str) -> str:
    start, end = markers
    i, j = text.find(start), text.find(end)
    if i < 0 or j < 0:
        raise ValueError(f"README.md is missing the marker {start if i < 0 else end}")
    if j < i:
        raise ValueError(f"README.md has {end} before {start}")
    return f"{text[:i + len(start)]}\n{body.strip(chr(10))}\n{text[j:]}"


def live_block(path: Path) -> str | None:
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return (f"Live check against `{data['host']}`: median {data['median_ms']} ms, p90 {data['p90_ms']} ms "
            f"over {data['n']} example queries (total time per request).")


def update_readme(readme: Path, eval_md: Path, live_json: Path) -> None:
    if not eval_md.is_file():
        raise FileNotFoundError(f"{eval_md} is not present; run make eval first")
    text = readme.read_text(encoding="utf-8")
    text = replace_between(text, EVAL_MARKERS, eval_md.read_text(encoding="utf-8"))
    live = live_block(live_json)
    if live is not None:
        text = replace_between(text, LIVE_MARKERS, live)
    else:
        replace_between(text, LIVE_MARKERS, "")  # still insist the markers exist
    readme.write_text(text, encoding="utf-8")


def main() -> int:
    try:
        update_readme(ROOT / "README.md", ROOT / "reports" / "eval.md", ROOT / "reports" / "live_timing.json")
    except (ValueError, FileNotFoundError) as exc:
        print(f"readme_tables: {exc}", file=sys.stderr)
        return 1
    print("README.md tables updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
