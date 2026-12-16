"""Evaluation report (§8.3): reports/eval.json, reports/eval.md, reports/failures.md.

Order: E3, E2 test, E1, gate. Stored query vectors only; deterministic (sorted by id, no timestamps),
so a clean-clone rerun is byte-identical. A set that cannot run is printed as "not run" with the reason.

Run: python -m evalkit.report
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

from app.search.fuse import state
from app.settings import Settings, get_settings
from evalkit.metrics import hit_metrics, proportion
from evalkit.systems import SYSTEMS, EvalIndex, QueryResult, QueryVectors, load_index, read_jsonl, run_set

SYSTEM_LABEL = {"bm25": "BM25", "dense": "Dense", "full": "Full"}
METRIC_LABEL = {"hit1": "Hit@1", "hit5": "Hit@5", "ci": "95% CI"}
# The labels this report prints, also written to eval.json so the web page shows the report's own words.
LABELS = {"systems": SYSTEM_LABEL, **METRIC_LABEL}  # S2 language names are added below S2_LANGS
E1_SENTENCE = ("Hindi names are hidden from the index for this set, so Full here is not the shipped product, "
               "and BM25 scores zero by construction.")
GATE_NOTE = "smoke set, written by us, not evidence"
S2_NOTE = ("the same 8 jobs described in 12 languages, written and labelled by an AI assistant (Claude), not by "
           "workers; it shows how results hold across languages and scripts, not evidence; 8 queries per language")
S2_LANGS = {"en": "English", "hi": "Hindi", "bn": "Bengali", "mr": "Marathi", "ta": "Tamil", "te": "Telugu",
            "gu": "Gujarati", "kn": "Kannada", "ml": "Malayalam", "pa": "Punjabi", "or": "Odia", "ur": "Urdu"}
LABELS["languages"] = S2_LANGS
S1_NOTE = ("written and labelled by an AI assistant (Claude), not by workers or by us; the same assistant chose the "
           "gold families, so this is a stress test across scripts, not evidence")
N_FAILURES = 10

# (report key, file, split filter or None, title, hide Hindi rows)
SETS = (
    ("e3", "e3.jsonl", None, "E3: real people's job descriptions", False),
    ("e2_test", "e2.jsonl", "test", "E2 test: NCO-2004 index titles", False),
    ("e1", "e1.jsonl", None, "E1: Hindi family names (e-Shram list)", True),
    ("gate", "gate.jsonl", None, f"Gate ({GATE_NOTE})", False),
    ("s1", "s1.jsonl", None, "S1: AI-written job descriptions", False),
    ("s2", "s2.jsonl", None, "S2: the same jobs in 12 languages (AI-written)", False),
)


def not_run(reason: str) -> dict:
    return {"status": "not run", "reason": reason}


def load_set(root: Path, filename: str, split: str | None) -> tuple[list[dict] | None, str]:
    path = root / "eval" / filename
    if not path.exists():
        return None, f"eval/{filename} not present"
    rows = read_jsonl(path)
    if split is not None:
        rows = [r for r in rows if r.get("split") == split]
    if not rows:
        return None, f"eval/{filename} has no {split + ' ' if split else ''}queries"
    return rows, ""


def systems_table(results: list[QueryResult]) -> dict:
    golds = [r.gold for r in results]
    return {s: hit_metrics([r.ranked[s] for r in results], golds) for s in SYSTEMS}


def confidence(results: list[QueryResult], settings: Settings) -> dict:
    """Share of queries in `ok`, and Full Hit@1 / Hit@5 inside `ok` and inside `low` (§6.4)."""
    by_state: dict[str, list[QueryResult]] = {"ok": [], "low": []}
    for r in results:
        by_state[state(True, np.asarray([r.best_dense]), settings.t_low)].append(r)
    out = {"t_low": settings.t_low, "calibrated": settings.calibrated,
           "share_ok": proportion(len(by_state["ok"]), len(results))}
    for name, group in by_state.items():
        out[name] = hit_metrics([r.ranked["full"] for r in group], [r.gold for r in group])
    return out


def e3_agreement(root: Path) -> dict | None:
    """Share of E3 lines labelled by both people with the same family, from the blind label files."""
    paths = [root / "eval" / "e3_labels_a.csv", root / "eval" / "e3_labels_b.csv"]
    if not all(p.exists() for p in paths):
        return None
    labels = []
    for p in paths:
        with p.open(encoding="utf-8", newline="") as fh:
            labels.append({row["id"].strip(): row["family_code"].strip() for row in csv.DictReader(fh)})
    both = sorted(set(labels[0]) & set(labels[1]))
    return proportion(sum(labels[0][i] == labels[1][i] for i in both), len(both))


def evaluate(settings: Settings) -> tuple[dict, dict[str, list[QueryResult]]]:
    root = settings.data_root
    report: dict = {"t_low": settings.t_low, "calibrated": settings.calibrated, "sets": {}, "labels": LABELS}
    results_by_set: dict[str, list[QueryResult]] = {}
    try:
        index: EvalIndex | None = load_index(settings)
        index_reason = ""
    except (FileNotFoundError, ValueError) as exc:
        index, index_reason = None, f"index not available ({exc})"
    qvecs = QueryVectors.load(root)
    for key, filename, split, _title, hide_hindi in SETS:
        rows, reason = load_set(root, filename, split)
        if rows is None:
            report["sets"][key] = not_run(reason)
            continue
        if index is None:
            report["sets"][key] = not_run(index_reason)
            continue
        missing = qvecs.missing([r["text"] for r in rows], settings.q_instr)
        if missing:
            report["sets"][key] = not_run(f"{len(missing)} of {len(rows)} queries have no stored vector "
                                          "(run make cache)")
            continue
        results = run_set(index, qvecs, rows, settings, hide_hindi=hide_hindi)
        results_by_set[key] = results
        entry: dict = {"status": "run", "n": len(results), "systems": systems_table(results)}
        if key == "e3":
            entry["agreement"] = e3_agreement(root)
            entry["confidence"] = confidence(results, settings)
        if key == "e1":
            entry["note"] = E1_SENTENCE
        if key == "gate":
            entry["note"] = GATE_NOTE
        if key == "s1":
            entry["note"] = S1_NOTE
        if key == "s2":
            entry["note"] = S2_NOTE
            entry["by_language"] = by_language(rows, results)
        report["sets"][key] = entry
    return report, results_by_set


def pct(p: dict) -> str:
    return (f"{100 * p['rate']:.1f}% ({p['hits']}/{p['n']}; {METRIC_LABEL['ci']} "
            f"{100 * p['wilson'][0]:.1f}–{100 * p['wilson'][1]:.1f})")


def by_language(rows: list[dict], results: list[QueryResult]) -> dict:
    """Hit@1 and Hit@5 per language and system for a set whose rows carry `lang`."""
    lang_of = {r["id"]: r.get("lang", "") for r in rows}
    out: dict = {}
    for lang in S2_LANGS:
        subset = [q for q in results if lang_of.get(q.id) == lang]
        if subset:
            out[lang] = systems_table(subset)
    return out


def md_by_language(by_lang: dict) -> list[str]:
    head = " | ".join(f"{SYSTEM_LABEL[s]} {METRIC_LABEL['hit1']} | {SYSTEM_LABEL[s]} {METRIC_LABEL['hit5']}"
                      for s in SYSTEMS)
    lines = [f"| Language | {head} |", "|---|" + "---|" * (2 * len(SYSTEMS))]
    for lang, table in by_lang.items():
        cells = " | ".join(f"{table[s]['hit1']['hits']}/{table[s]['hit1']['n']} | "
                           f"{table[s]['hit5']['hits']}/{table[s]['hit5']['n']}" for s in SYSTEMS)
        lines.append(f"| {S2_LANGS[lang]} | {cells} |")
    return lines


def md_systems(entry: dict) -> list[str]:
    lines = [f"| System | {METRIC_LABEL['hit1']} | {METRIC_LABEL['hit5']} |", "|---|---|---|"]
    for s in SYSTEMS:
        m = entry["systems"][s]
        lines.append(f"| {SYSTEM_LABEL[s]} | {pct(m['hit1'])} | {pct(m['hit5'])} |")
    return lines


def md_confidence(conf: dict) -> list[str]:
    note = "" if conf["calibrated"] else " (not calibrated: nothing is marked low)"
    lines = [f"Confidence threshold T_low = {conf['t_low']:.4f}{note}.", "",
             f"Share of E3 in `ok`: {pct(conf['share_ok'])}", "",
             "| State | n | Full Hit@1 | Full Hit@5 |", "|---|---|---|---|"]
    for name in ("ok", "low"):
        m = conf[name]
        if m["n"]:
            lines.append(f"| {name} | {m['n']} | {pct(m['hit1'])} | {pct(m['hit5'])} |")
        else:
            lines.append(f"| {name} | 0 | not measured (no queries) | not measured (no queries) |")
    return lines


def render_md(report: dict) -> str:
    lines = ["# Evaluation", "",
             "Family level. Hit@k: the gold family is among the top k families. "
             "Intervals are 95% Wilson intervals. Query vectors are the stored ones in eval/.", ""]
    for key, _file, _split, title, _hide in SETS:
        entry = report["sets"][key]
        lines += [f"## {title}", ""]
        if key == "e1":
            lines += [E1_SENTENCE, ""]
        if key == "s1":
            lines += [S1_NOTE[0].upper() + S1_NOTE[1:] + ".", ""]
        if key == "s2":
            lines += [S2_NOTE[0].upper() + S2_NOTE[1:] + ".", ""]
        if entry["status"] != "run":
            lines += [f"not run: {entry['reason']}", ""]
            continue
        lines += md_systems(entry) + [""]
        if key == "s2" and entry.get("by_language"):
            lines += md_by_language(entry["by_language"]) + [""]
        if key == "e3":
            agreement = entry.get("agreement")
            lines += [f"Label agreement before discussion: {pct(agreement)}" if agreement
                      else "Label agreement before discussion: not available (label files not present)", ""]
            lines += md_confidence(entry["confidence"]) + [""]
    return "\n".join(lines).rstrip("\n") + "\n"


def md_cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def render_failures(report: dict, results_by_set: dict[str, list[QueryResult]], index_titles: dict[str, str]) -> str:
    source = "e3" if "e3" in results_by_set else ("e2_test" if "e2_test" in results_by_set else None)
    lines = ["# Failures", ""]
    if source is None:
        lines += ["not run: neither E3 nor E2 test could be evaluated", ""]
        return "\n".join(lines).rstrip("\n") + "\n"
    label = "E3" if source == "e3" else "E2 test (E3 not run)"
    misses = [r for r in results_by_set[source] if r.ranked["full"][:1] != [r.gold]][:N_FAILURES]
    lines += [f"First {len(misses)} queries, in id order, where Full's top family is not the gold family. Set: {label}.",
              "", "| Id | Query | Gold family | Our top 1 | Cause |", "|---|---|---|---|---|"]
    for r in misses:
        top = r.ranked["full"][0] if r.ranked["full"] else ""
        gold = f"{r.gold} {index_titles.get(r.gold, '')}".strip()
        ours = f"{top} {index_titles.get(top, '')}".strip() if top else "none"
        lines.append(f"| {r.id} | {md_cell(r.text)} | {md_cell(gold)} | {md_cell(ours)} |  |")
    return "\n".join(lines).rstrip("\n") + "\n"


def write_reports(settings: Settings) -> dict:
    report, results_by_set = evaluate(settings)
    out = settings.data_root / "reports"
    out.mkdir(parents=True, exist_ok=True)
    (out / "eval.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                   encoding="utf-8")
    (out / "eval.md").write_text(render_md(report), encoding="utf-8")
    titles = _family_titles(settings.data_root)
    (out / "failures.md").write_text(render_failures(report, results_by_set, titles), encoding="utf-8")
    return report


def _family_titles(root: Path) -> dict[str, str]:
    path = root / "data" / "processed" / "families.jsonl"
    return {f["code"]: f["title"] for f in read_jsonl(path)} if path.exists() else {}


def main() -> int:
    settings = get_settings()
    report = write_reports(settings)
    for key, entry in report["sets"].items():
        if entry["status"] == "run":
            full = entry["systems"]["full"]
            print(f"{key}: n {entry['n']}, Full Hit@1 {full['hit1']['hits']}, Hit@5 {full['hit5']['hits']}")
        else:
            print(f"{key}: not run ({entry['reason']})")
    print("wrote reports/eval.json, reports/eval.md, reports/failures.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
