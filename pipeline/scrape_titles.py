"""Fetch the NCO-2015 title table from dge.gov.in and save raw HTML plus data/raw/titles.csv."""
from __future__ import annotations

import csv
import re
import sys
import time
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

from app.settings import get_settings

URL = "https://dge.gov.in/nat?page={page}"
PAGES = range(0, 7)
USER_AGENT = "pesha-nco-finder/0.1 (hackathon research)"
TIMEOUT_S = 30.0
RETRIES = 2
PAUSE_S = 1.0
HEADER = ["S.No.", "Occupational Title", "NCO 2015", "NCO 2004", "Division", "Sub Division", "Group", "Family"]
COLUMNS = ["s_no", "title", "nco2015", "nco2004", "division", "sub_division", "group", "family"]
CODE_RE = re.compile(r"^\d{4}\.\d{4}$")


def _cell_text(cell) -> str:
    return " ".join(cell.get_text(" ", strip=True).split())


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def parse_rows(html: str) -> list[dict[str, str]]:
    """Parse rows by cell from every title table on the page (the site splits rows into one table per group).

    An empty cell stays empty; columns never shift."""
    soup = BeautifulSoup(html, "html.parser")
    wanted = [_norm(h) for h in HEADER]
    rows: list[dict[str, str]] = []
    for table in soup.find_all("table"):
        header_cells = table.find_all("th")
        if [_norm(_cell_text(c)) for c in header_cells[: len(wanted)]] != wanted:
            continue
        for tr in table.find_all("tr"):
            cells = tr.find_all("td")
            if not cells:
                continue
            if len(cells) != len(COLUMNS):
                raise ValueError(f"expected {len(COLUMNS)} cells, found {len(cells)}: {_cell_text(tr)[:80]!r}")
            rows.append(dict(zip(COLUMNS, (_cell_text(c) for c in cells))))
    return rows


def fetch_page(client: httpx.Client, page: int) -> str:
    last: Exception | None = None
    for attempt in range(RETRIES + 1):
        try:
            response = client.get(URL.format(page=page))
            response.raise_for_status()
            return response.text
        except httpx.HTTPError as exc:
            last = exc
            if attempt < RETRIES:
                time.sleep(PAUSE_S)
    raise RuntimeError(f"page {page} failed after {RETRIES + 1} attempts: {last}")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    raw_dir = get_settings().data_root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    all_rows: list[dict[str, str]] = []
    with httpx.Client(timeout=TIMEOUT_S, headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client:
        for page in PAGES:
            html = fetch_page(client, page)
            (raw_dir / f"nat_page_{page}.html").write_text(html, encoding="utf-8")
            rows = parse_rows(html)
            print(f"page {page}: {len(rows)} rows")
            if not rows:
                break
            all_rows.extend(rows)
            time.sleep(PAUSE_S)
    if not all_rows:
        print("no rows scraped", file=sys.stderr)
        return 1
    write_csv(raw_dir / "titles.csv", all_rows)
    matching = sum(1 for r in all_rows if CODE_RE.match(r["nco2015"]))
    empty_2004 = sum(1 for r in all_rows if not r["nco2004"])
    print(f"total rows: {len(all_rows)}")
    print(f"nco2015 matching ^\\d{{4}}\\.\\d{{4}}$: {matching}")
    print(f"nco2004 empty: {empty_2004}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
