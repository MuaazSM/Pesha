"""Build data/processed/jobs_ncs.csv: real job posts from the National Career Service portal, grouped by NCO family.

Input: data/processed/jobs_ncs_raw.jsonl, one job post per line. Posts were found by typing keywords into the public
NCS job search (https://ncs.gov.in/job-listing, no login) and then each was opened on its own NCS page
(https://ncs.gov.in/job-listing/applying?id=<id>); every field comes from that page, on the date in `seen_on`:
`id` (the post's NCS id), `title`, `employer`, `location` (the state shown), `experience`, plus `keyword` (the search
that found it). A post whose own page could not be read is not in the file.

A post joins an NCO-2015 family only by the fixed title rules below, read top to bottom; the first rule
whose pattern is found in the post's own title wins, and a post no rule matches is left out. No model is
used and nothing in a post is changed: titles, employers and places are kept exactly as NCS shows them.
Posts whose title carries a phone number (usually agents, not employers) or names work abroad (a common route for
fraud against workers) are left out.

Also writes web/public/jobs.json (the same rows by family) for the website.

Output columns: family_code, family_title, ncs_id, title, employer, location, experience, url, seen_on.
At most MAX_PER_FAMILY posts per family, newest NCS id first; a post with the same title, employer and place as one
already kept is left out.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

from app.settings import get_settings

MAX_PER_FAMILY = 25
URL = "https://ncs.gov.in/job-listing/applying?id={id}"
PHONE = re.compile(r"\d{8,}|\d{5}\s\d{5}")
# Posts for work abroad are left out: overseas job offers are a common route for fraud against workers.
ABROAD = re.compile(r"\b(abroad|overseas|singapore|ireland|germany|australia|canada|dubai|uk|usa|europe|new zealand|"
                    r"gulf|saudi|qatar|kuwait|oman|luxembourg|netherlands|sweden|japan|russia|malaysia)\b", re.I)

# (family code, pattern on the post's title, case-insensitive). Order matters: specific before general.
RULES: list[tuple[str, str]] = [
    ("8331", r"\bbus\b"),
    ("8344", r"\bfork ?lift|reach truck"),
    ("8332", r"\btruck|\blorry|\btrailer|\btipper|\bdumper|heavy vehicle|\bhmv\b"),
    ("9621", r"\bdelivery|\bcourier"),
    ("8322", r"\bdriver|chauffeur"),
    ("7531", r"\btailor|\bdarzi|dress ?maker"),
    ("8153", r"sewing machine|\bstitching|\bsewing"),
    ("7112", r"\bmason|\bbrick"),
    ("9412", r"kitchen (helper|steward|assistant)|dish ?wash|utility (worker|boy)"),
    ("5120", r"\bcook\b|\bcooks\b|\bchef\b|\bcommis\b|\bhalwai"),
    ("5414", r"security guard|\bguard\b|watchman|chowkidar|chokidar|security (man|officer|supervisor)"),
    ("9111", r"\bmaid\b|domestic (help|worker)|house ?help"),
    ("9112", r"house ?keep|\bcleaner|\bcleaning|janitor|sweeper|\bsafai"),
    ("7411", r"electrician|wireman|electric(al)? technician"),
    ("7126", r"\bplumber"),
    ("7115", r"\bcarpenter"),
    ("5141", r"\bhair|\bbarber"),
    ("5142", r"beautician|beauty|make-?up artist|\bspa\b"),
    ("7212", r"\bwelder|\bwelding"),
    ("7127", r"\b(ac|a\.c\.|hvac|refrigeration)\b.*(mechanic|technician)"),
    ("7231", r"\bmechanic"),
    ("7233", r"\bfitter\b"),
    ("5131", r"\bwaiter|\bsteward|\bf ?(&|n) ?b (associate|service|captain)"),
    ("7131", r"\bpainter"),
    ("9321", r"\bpacker|\bpacking"),
    ("9333", r"\bloader|loading|unloading"),
    ("9313", r"construction (labour|helper|worker)"),
    ("9211", r"farm (labour|worker|hand|helper)"),
    ("5329", r"ward (boy|attendant)|patient care|nursing assistant"),
    ("5322", r"caretaker|care ?giver|elder ?care|home care"),
    ("5311", r"\bnanny|baby ?sitter|baby ?care|child ?care"),
    ("4226", r"\breceptionist|front office"),
    ("4222", r"tele ?caller|tele ?sales|call cent(er|re)|customer (care|support)"),
    ("4132", r"data entry"),
    ("4321", r"store ?keeper|warehouse (associate|assistant|executive|helper)|\bpicker\b|inventory"),
    ("3213", r"pharmacy (assistant|helper)|pharmacist assistant"),
    ("6122", r"\bpoultry"),
    ("6111", r"\bagricultur(e|al) (worker|labour)|\bfarmer\b"),
    ("5223", r"retail sales|sales (associate|girl|boy)|store (associate|staff)|showroom sales|counter sales|shop (assistant|helper)"),
    ("7421", r"(mobile|tv|electronics?) (repair|technician|mechanic)"),
    ("9520", r"street vendor|\bhawker|\bpheriwala"),
    ("6222", r"\bfisher(man|men)?\b|fish farm"),
]
_COMPILED = [(code, re.compile(pattern, re.I)) for code, pattern in RULES]


def family_for(title: str) -> str | None:
    """The family code of the first rule that matches the title, or None."""
    if PHONE.search(title) or ABROAD.search(title):
        return None
    for code, pattern in _COMPILED:
        if pattern.search(title):
            return code
    return None


def family_titles(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8", newline="") as fh:
        return {row["code"]: row["title"] for row in csv.DictReader(fh)}


def build(raw: list[dict[str, str]], titles: dict[str, str]) -> list[dict[str, str]]:
    seen: set[str] = set()
    same_post: set[tuple[str, str, str]] = set()  # one employer posting the same job several times
    per_family: dict[str, list[dict[str, str]]] = {}
    for post in raw:
        ncs_id = str(post.get("id") or "").strip()
        title = str(post.get("title") or "").strip()
        if not ncs_id.isdigit() or not title or ncs_id in seen:
            continue
        code = family_for(title)
        if code is None or code not in titles:
            continue
        seen.add(ncs_id)
        key = (title.casefold(), str(post.get("employer") or "").strip().casefold(),
               str(post.get("location") or "").strip().casefold())
        if key in same_post:
            continue
        same_post.add(key)
        rows = per_family.setdefault(code, [])
        if len(rows) < MAX_PER_FAMILY:
            rows.append({
                "family_code": code,
                "family_title": titles[code],
                "ncs_id": ncs_id,
                "title": title,
                "employer": str(post.get("employer") or "").strip(),
                "location": str(post.get("location") or "").strip(),
                "experience": str(post.get("experience") or "").strip(),
                "url": URL.format(id=ncs_id),
                "seen_on": str(post.get("seen_on") or "").strip(),
            })
    return [row for code in sorted(per_family) for row in per_family[code]]


FIELDS = ["family_code", "family_title", "ncs_id", "title", "employer", "location", "experience", "url", "seen_on"]


def write_web_json(rows: list[dict[str, str]], path: Path) -> None:
    """The same rows for the website, by family: the page fetches /jobs.json from its own origin."""
    by_family: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        by_family.setdefault(row["family_code"], []).append(
            {key: row[key] for key in ("title", "employer", "location", "experience", "url")})
    seen = sorted({row["seen_on"] for row in rows if row["seen_on"]})
    data = {"source": "National Career Service (ncs.gov.in)", "seen_on": seen[-1] if seen else "", "families": by_family}
    path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8")


def main() -> int:
    processed = get_settings().data_root / "data" / "processed"
    raw_path = processed / "jobs_ncs_raw.jsonl"
    if not raw_path.is_file():
        print(f"missing {raw_path}", file=sys.stderr)
        return 1
    raw = [json.loads(line) for line in raw_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = build(raw, family_titles(processed / "families.csv"))
    out = processed / "jobs_ncs.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    write_web_json(rows, get_settings().data_root / "web" / "public" / "jobs.json")
    families = len({row["family_code"] for row in rows})
    print(f"raw posts {len(raw)} -> kept {len(rows)} posts in {families} families -> {out.name}")
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
