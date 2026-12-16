"""Write reports/first_screen.md: the landing page's example query through keyword search and through the tool.

The example is `[web] example_query` from config/config.toml. Its gold family is read from the evaluation sets in
eval/ (the first row with the same text and a non-empty gold family). Answers use stored query vectors only
(EMBED_BACKEND=cache), so this needs no API key and gives the same output on every run.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from app.search.normalize import normalize
from app.settings import get_settings, reset_settings

EVAL_SETS = ("e3", "gate", "e2", "s1", "demo")


def gold_for(root: Path, query: str) -> tuple[str, str] | None:
    """(gold family, set name) of the first evaluation row whose text equals the query."""
    key = normalize(query).lower()
    for name in EVAL_SETS:
        path = root / "eval" / f"{name}.jsonl"
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if normalize(row["text"]).lower() == key and row.get("gold_family"):
                return row["gold_family"], name
    return None


def family_line(rank: int, fam: dict, gold: str) -> str:
    mark = " (gold)" if fam["family_code"] == gold else ""
    return f"{rank}. {fam['family_code']} {fam['family_title']}{mark}"


def render(query: str, gold: str, source: str, body: dict) -> str:
    ours = body["results"]
    keyword = body.get("keyword_results") or []
    lines = ["# First-screen example", "",
             f"Query: `{query}`", "",
             f"Gold family: {gold} (from eval/{source}.jsonl)", "",
             f"State: {body['state']} · answer source: {body['embed_source']}", "",
             "## Keyword search (BM25), top 5", ""]
    lines += [family_line(i, f, gold) for i, f in enumerate(keyword[:5], 1)] or ["no results"]
    lines += ["", "## This tool, top 5", ""]
    lines += [family_line(i, f, gold) for i, f in enumerate(ours[:5], 1)]
    return "\n".join(lines) + "\n"


def main() -> int:
    os.environ["EMBED_BACKEND"] = "cache"
    reset_settings()
    settings = get_settings()
    from app.state import build_runtime

    query = settings.example_query
    found = gold_for(settings.data_root, query)
    if found is None:
        print(f"no gold family for the example query {query!r} in eval/", file=sys.stderr)
        return 1
    gold, source = found
    result = build_runtime(settings).service.search(query, True)
    body = result if isinstance(result, dict) else result.model_dump()
    out = settings.data_root / "reports" / "first_screen.md"
    out.write_text(render(query, gold, source, body), encoding="utf-8")
    ours = [f["family_code"] for f in body["results"]]
    keyword = [f["family_code"] for f in body.get("keyword_results") or []]
    print(f"example {query!r}: gold {gold}; ours rank {ours.index(gold) + 1 if gold in ours else '-'}; "
          f"keyword rank {keyword.index(gold) + 1 if gold in keyword[:5] else '-'}; state {body['state']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
