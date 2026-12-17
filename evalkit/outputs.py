"""Every E3 query, what each system returned, and whether it was right: reports/e3_outputs.md and .csv.

Runs on the committed index and the stored query vectors (eval/), so it needs no API key and makes no model call.
Usage: python -m evalkit.outputs
"""

from __future__ import annotations

import csv
import sys

from app.settings import get_settings
from evalkit.report import _family_titles, evaluate, md_cell
from evalkit.systems import read_jsonl

TOP_K = 5


def mark(ranked: list[str], gold: str) -> str:
    """1 when gold is first, 2 to 5 when it is that far down, '-' when it is not in the top five."""
    top = ranked[:TOP_K]
    return str(top.index(gold) + 1) if gold in top else "-"


def main() -> int:
    settings = get_settings()
    root = settings.data_root
    _report, results_by_set = evaluate(settings)
    results = results_by_set.get("e3")
    if not results:
        print("E3 could not be evaluated (no index or no stored vectors)", file=sys.stderr)
        return 1
    rows = {r["id"]: r for r in read_jsonl(root / "eval" / "e3.jsonl")}
    titles = _family_titles(root)
    name = lambda code: f"{code} {titles.get(code, '')}".strip()  # noqa: E731

    out = root / "reports"
    with (out / "e3_outputs.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "script", "query", "gold_family", "full_rank_of_gold", "full_top5",
                         "bm25_rank_of_gold", "bm25_top5"])
        for r in results:
            writer.writerow([r.id, rows[r.id].get("script", ""), r.text, r.gold,
                             mark(r.ranked["full"], r.gold), " ".join(r.ranked["full"][:TOP_K]),
                             mark(r.ranked["bm25"], r.gold), " ".join(r.ranked["bm25"][:TOP_K])])

    full1 = sum(mark(r.ranked["full"], r.gold) == "1" for r in results)
    full5 = sum(mark(r.ranked["full"], r.gold) != "-" for r in results)
    bm1 = sum(mark(r.ranked["bm25"], r.gold) == "1" for r in results)
    bm5 = sum(mark(r.ranked["bm25"], r.gold) != "-" for r in results)
    n = len(results)
    lines = [
        "# E3: every query, what came back, and whether it was right",
        "",
        "Written by `python -m evalkit.outputs` from the committed index and the stored query vectors; no model call.",
        "Rank of the right family: `1` means first, `2` to `5` its place in the top five, `-` not in the top five.",
        f"Pesha (shipped): right family first for {full1} of {n}, in the top five for {full5} of {n}.",
        f"Keyword search (BM25) on the same official text: first for {bm1} of {n}, in the top five for {bm5} of {n}.",
        "Labels were made blind by two people and committed before any line was embedded (`eval/e3_*.csv`).",
        "",
        "| Id | Script | Query | Right family (label) | Pesha rank | Pesha first answer | Keyword rank | Keyword first answer |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        full_top = r.ranked["full"][0] if r.ranked["full"] else ""
        bm_top = r.ranked["bm25"][0] if r.ranked["bm25"] else ""
        lines.append(
            f"| {r.id} | {rows[r.id].get('script', '')} | {md_cell(r.text)} | {md_cell(name(r.gold))} | "
            f"{mark(r.ranked['full'], r.gold)} | {md_cell(name(full_top)) if full_top else 'none'} | "
            f"{mark(r.ranked['bm25'], r.gold)} | {md_cell(name(bm_top)) if bm_top else 'none'} |"
        )
    (out / "e3_outputs.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"E3: n {n}; Pesha first {full1}, top five {full5}; keyword first {bm1}, top five {bm5}")
    print("wrote reports/e3_outputs.md, reports/e3_outputs.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
