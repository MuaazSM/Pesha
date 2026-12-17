"""Build web/public/schemes.json: Government of India schemes that name a kind of work, by NCO-2015 family.

Input: data/processed/schemes.json, collected by hand from each scheme's official page (sources, dates and the exact
quotes are in reports/schemes_sources.md). Each scheme has its official name, official URL, one sentence copied
verbatim from the official page saying who it is for, and the trades or occupations the page names, each mapped to
NCO-2015 families only where the trade plainly is that family. Nothing is reworded; no model is used.

Output: {"seen_on", "schemes": {id: {name, url, for_whom}}, "families": {family_code: [{scheme, trade}]}}.
A scheme is listed for a family only through a trade its own page names. Links point only to official sites.
"""
from __future__ import annotations

import json
import sys
from urllib.parse import urlparse

from app.settings import get_settings

OFFICIAL_HOSTS = (".gov.in", ".nic.in", "maandhan.in")


def is_official(url: str) -> bool:
    host = urlparse(url).hostname or ""
    return urlparse(url).scheme == "https" and any(host == h.lstrip(".") or host.endswith(h) for h in OFFICIAL_HOSTS)


def quote(text: str) -> str:
    """The official sentence as copied. A quote that only introduces a list (ends in ":") says nothing alone and is
    dropped; a quote cut before its end is marked with "…". Nothing is reworded."""
    text = " ".join(text.split())
    if not text or text.endswith(":"):
        return ""
    return text if text.endswith((".", "!", "?")) else text + " …"


def build(data: dict) -> dict:
    schemes: dict[str, dict[str, str]] = {}
    families: dict[str, list[dict[str, str]]] = {}
    for scheme in data.get("schemes", []):
        url = str(scheme.get("url") or "")
        if not is_official(url) or not scheme.get("name"):
            continue
        sid = str(scheme["id"])
        schemes[sid] = {"name": scheme["name"], "url": url, "for_whom": quote(str(scheme.get("for_whom") or ""))}
        for trade in scheme.get("trades", []):
            for code in trade.get("family_codes", []):
                entry = {"scheme": sid, "trade": str(trade["trade"])}
                if entry not in families.setdefault(str(code), []):
                    families[str(code)].append(entry)
    return {"seen_on": data.get("seen_on", ""), "schemes": schemes,
            "families": {code: families[code] for code in sorted(families)}}


def main() -> int:
    root = get_settings().data_root
    source = root / "data" / "processed" / "schemes.json"
    if not source.is_file():
        print(f"missing {source}", file=sys.stderr)
        return 1
    out = build(json.loads(source.read_text(encoding="utf-8")))
    (root / "web" / "public" / "schemes.json").write_text(
        json.dumps(out, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print(f"schemes {len(out['schemes'])}, families with a scheme {len(out['families'])} -> web/public/schemes.json")
    return 0 if out["schemes"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
