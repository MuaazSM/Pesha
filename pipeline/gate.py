"""T2 and T3: the gate (PRD 6.3). Dense only, `title` and `family` views, expected family in the top 5.

Embeds the 30 gate texts under q_instr and under q_instr_alt, scores both, keeps the higher (a tie keeps
q_instr), and rewrites the q_instr line of config/config.toml if the alternative wins. Writes reports/gate.json.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import numpy as np

from app.embed.base import Embedder
from app.search.dense import family_dense
from app.settings import Settings, get_settings
from pipeline.build_records import read_jsonl
from pipeline.embed_queries import embed_new, read_set, vectors_for

GATE_VIEWS = ("title", "family")
TOP_K = 5
BANDS = (  # (minimum hits, band wording of PRD 6.3, decision)
    (18, "18 or more of 30", "Proceed."),
    (9, "9 to 17", "Proceed; descriptions become essential; re-run when they are in."),
    (0, "8 or fewer", "Stop and decide together whether to change idea."),
)
A6_MAX_ROMAN_HITS = 6
Q_INSTR_LINE = re.compile(r'^q_instr\s*=.*$', re.MULTILINE)


def band_for(hits: int) -> tuple[str, str]:
    for minimum, band, decision in BANDS:
        if hits >= minimum:
            return band, decision
    raise ValueError(hits)


def load_index(settings: Settings) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[str]]:
    """(vectors, family index per row, title/family row mask, family codes)."""
    root = settings.data_root
    families = read_jsonl(root / "data" / "processed" / "families.jsonl")
    codes = [f["code"] for f in families]
    position = {code: i for i, code in enumerate(codes)}
    meta = read_jsonl(root / "index" / "vector_meta.jsonl")
    vectors = np.load(root / "index" / "vectors.f16.npy").astype(np.float32)
    row_family = np.asarray([position[m["family"]] for m in meta], dtype=np.int64)
    mask = np.asarray([m["view"] in GATE_VIEWS for m in meta], dtype=bool)
    return vectors, row_family, mask, codes


def score_instruction(settings: Settings, queries: list[dict], instruction: str,
                      index: tuple[np.ndarray, np.ndarray, np.ndarray, list[str]]) -> list[dict[str, Any]]:
    V, row_family, mask, codes = index
    q_vectors = vectors_for(settings, [q["text"] for q in queries], instruction)
    rows = []
    for query, q in zip(queries, q_vectors):
        scores = family_dense(V, row_family, q, mask)
        top = np.argsort(-scores, kind="stable")[:TOP_K]
        rows.append({
            "id": query["id"], "text": query["text"], "subset": query["subset"],
            "gold_family": query["gold_family"],
            "top5": [codes[i] for i in top],
            "best_score": round(float(scores[top[0]]), 6),
            "hit": query["gold_family"] in [codes[i] for i in top],
        })
    return rows


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_subset: dict[str, dict[str, int]] = {}
    for row in rows:
        cell = by_subset.setdefault(row["subset"], {"hits": 0, "total": 0})
        cell["total"] += 1
        cell["hits"] += int(row["hit"])
    return {"hits": sum(r["hit"] for r in rows), "total": len(rows), "by_subset": dict(sorted(by_subset.items()))}


def choose(hits_main: int, hits_alt: int) -> str:
    """The alternative must be strictly higher; a tie keeps q_instr."""
    return "q_instr_alt" if hits_alt > hits_main else "q_instr"


def rewrite_q_instr(config_path: Path, instruction: str) -> None:
    text = config_path.read_text(encoding="utf-8")
    line = f"q_instr = {json.dumps(instruction, ensure_ascii=False)}"
    new, count = Q_INSTR_LINE.subn(lambda _m: line, text, count=1)
    if count != 1:
        raise SystemExit("no q_instr line found in config/config.toml")
    config_path.write_text(new, encoding="utf-8")


def build_report(settings: Settings, rows_main: list[dict], rows_alt: list[dict]) -> dict[str, Any]:
    main, alt = summarise(rows_main), summarise(rows_alt)
    chosen = choose(main["hits"], alt["hits"])
    chosen_summary = alt if chosen == "q_instr_alt" else main
    band, decision = band_for(chosen_summary["hits"])
    roman = chosen_summary["by_subset"].get("roman", {"hits": 0, "total": 0})
    queries = []
    for a, b in zip(rows_main, rows_alt):
        queries.append({"id": a["id"], "text": a["text"], "subset": a["subset"], "gold_family": a["gold_family"],
                        "q_instr": {k: a[k] for k in ("top5", "best_score", "hit")},
                        "q_instr_alt": {k: b[k] for k in ("top5", "best_score", "hit")}})
    return {
        "views": list(GATE_VIEWS), "top_k": TOP_K,
        "q_instr": {"text": settings.q_instr, **main},
        "q_instr_alt": {"text": settings.q_instr_alt, **alt},
        "chosen": chosen,
        "chosen_text": settings.q_instr_alt if chosen == "q_instr_alt" else settings.q_instr,
        "chosen_hits": chosen_summary["hits"],
        "band": band, "decision": decision,
        "romanised": {"hits": roman["hits"], "total": roman["total"],
                      "a6_score_condition_met": roman["hits"] <= A6_MAX_ROMAN_HITS},
        "queries": queries,
    }


def run(settings: Settings, embedder: Embedder, config_path: Path | None = None,
        report_path: Path | None = None, say=print) -> dict[str, Any]:
    queries = read_set(settings, "gate")
    if not queries:
        raise SystemExit("eval/gate.jsonl is missing or empty")
    items = [(q["text"], "gate") for q in queries]
    for instruction in dict.fromkeys((settings.q_instr, settings.q_instr_alt)):
        embed_new(settings, embedder, items, instruction)
    index = load_index(settings)
    rows_main = score_instruction(settings, queries, settings.q_instr, index)
    rows_alt = score_instruction(settings, queries, settings.q_instr_alt, index)
    report = build_report(settings, rows_main, rows_alt)

    report_path = report_path or settings.data_root / "reports" / "gate.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if report["chosen"] == "q_instr_alt":
        rewrite_q_instr(config_path or settings.data_root / "config" / "config.toml", settings.q_instr_alt)
    for line in summary_lines(report):
        say(line)
    return report


def subset_text(summary: dict[str, Any]) -> str:
    return "  ".join(f"{name} {cell['hits']}/{cell['total']}" for name, cell in summary["by_subset"].items())


def summary_lines(report: dict[str, Any]) -> list[str]:
    main, alt = report["q_instr"], report["q_instr_alt"]
    rewritten = report["chosen"] == "q_instr_alt"
    roman = report["romanised"]
    return [
        f"gate: dense only, views {'+'.join(report['views'])}, expected family in top {report['top_k']}",
        f"q_instr     {main['hits']}/{main['total']}  ({subset_text(main)})  {main['text']}",
        f"q_instr_alt {alt['hits']}/{alt['total']}  ({subset_text(alt)})  {alt['text']}",
        f"chosen: {report['chosen']} with {report['chosen_hits']} of {main['total']}",
        "config/config.toml q_instr REWRITTEN to the alternative" if rewritten else "config/config.toml q_instr unchanged",
        f"band: {report['band']}",
        f"decision: {report['decision']}",
        f"romanised subset: {roman['hits']}/{roman['total']}  (A6 score condition "
        f"{'met' if roman['a6_score_condition_met'] else 'not met'}: 6 or fewer of 12)",
        f"misses: {sum(1 for q in report['queries'] if not q[report['chosen']]['hit'])} of {main['total']}",
        "wrote reports/gate.json",
    ]


def main() -> int:
    from app.embed.api import ApiEmbedder  # the only model access (C3)

    settings = get_settings()
    run(settings, ApiEmbedder(settings))
    return 0


if __name__ == "__main__":
    sys.exit(main())
