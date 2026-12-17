"""Build web/public/apprenticeships.json: paid apprenticeship openings from the government's Apprenticeship portal,
by NCO-2015 family.

Input: data/processed/jobs_apprentice_raw.jsonl, read on `seen_on` from the portal's open search API
(api.apprenticeshipindia.gov.in/opportunities/search) by exact course name; data/processed/jobs_apprentice_courses.json
holds the fixed course -> family table used (a course joins a family only when its name plainly names that trade).
Title, employer and location are kept exactly as the portal returned them. `stipend` is the portal's two monthly
stipend figures joined as "from-upto" (one figure when they are equal); the portal's own page shows it per month.

Output: {"seen_on", "families": {family_code: [{title, employer, location, stipend, posted, url}]}}, at most
MAX_PER_FAMILY per family, most recently posted first; one employer's repeated opening in one place is kept once.
No model is used.
"""
from __future__ import annotations

import json
import sys

from app.settings import get_settings

MAX_PER_FAMILY = 25
PREFIX = "https://www.apprenticeshipindia.gov.in/apprenticeship/opportunity-view/"
FIELDS = ("title", "employer", "location", "stipend", "posted", "url")


def build(raw: list[dict[str, str]]) -> dict:
    families: dict[str, list[dict[str, str]]] = {}
    seen: set[tuple[str, str, str, str]] = set()
    for row in sorted(raw, key=lambda r: (str(r.get("posted") or ""), str(r.get("id") or "")), reverse=True):
        code, url, title = str(row.get("family_code") or ""), str(row.get("url") or ""), str(row.get("title") or "")
        if not code or not title or not url.startswith(PREFIX):
            continue
        key = (code, title.casefold(), str(row.get("employer") or "").casefold(), str(row.get("location") or "").casefold())
        if key in seen:
            continue
        seen.add(key)
        rows = families.setdefault(code, [])
        if len(rows) < MAX_PER_FAMILY:
            rows.append({field: str(row.get(field) or "").strip() for field in FIELDS})
    seen_on = sorted({str(r.get("seen_on") or "") for r in raw} - {""})
    return {"seen_on": seen_on[-1] if seen_on else "", "families": {c: families[c] for c in sorted(families)}}


def main() -> int:
    root = get_settings().data_root
    source = root / "data" / "processed" / "jobs_apprentice_raw.jsonl"
    if not source.is_file():
        print(f"missing {source}", file=sys.stderr)
        return 1
    raw = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
    out = build(raw)
    (root / "web" / "public" / "apprenticeships.json").write_text(
        json.dumps(out, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    kept = sum(len(v) for v in out["families"].values())
    print(f"apprenticeship openings {len(raw)} -> shown {kept} in {len(out['families'])} families -> web/public/apprenticeships.json")
    return 0 if kept else 1


if __name__ == "__main__":
    raise SystemExit(main())
