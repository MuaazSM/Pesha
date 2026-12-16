"""Download NCO-2015 Volume II-A, Volume II-B and the NCO-2004 alphabetical index into data/raw/ (skip if present)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import httpx

from app.settings import get_settings

USER_AGENT = "pesha-nco-finder/0.1 (hackathon research)"
TIMEOUT_S = 120.0
RETRIES = 2
PAUSE_S = 2.0

# Exact locations from the product specification (Sources table).
PDFS: dict[str, str] = {
    "National_Classification_of_Occupations_Vol_II-A-2015.pdf":
        "https://dge.gov.in/sites/default/files/2024-05/National_Classification_of_Occupations_Vol_II-A-2015.pdf",
    "National_Classification_of_Occupations_Vol_II-B-2015.pdf":
        "https://dge.gov.in/sites/default/files/2024-05/National_Classification_of_Occupations_Vol_II-B-2015.pdf",
    # The dge.gov.in page and file now return 404; this is the Internet Archive's copy of that same address
    # (captured 13 Dec 2024, sha256 563bcd3559d683905589d50f6a66292ecb600a31ba1d4f2cab0e959db2858e92, 127 pages).
    "AlphabeticalIndex.pdf":
        "https://web.archive.org/web/20241213092149id_/https://dge.gov.in/dge/sites/default/files/2023-07/AlphabeticalIndex.pdf",
}
VOL_IIA = "National_Classification_of_Occupations_Vol_II-A-2015.pdf"
VOL_IIB = "National_Classification_of_Occupations_Vol_II-B-2015.pdf"


def is_pdf(path: Path) -> bool:
    with path.open("rb") as handle:
        return handle.read(5) == b"%PDF-"


def download(client: httpx.Client, url: str, dest: Path) -> None:
    last: Exception | None = None
    for attempt in range(RETRIES + 1):
        try:
            response = client.get(url)
            response.raise_for_status()
            if not response.content.startswith(b"%PDF-"):
                raise ValueError(f"not a PDF (content-type {response.headers.get('content-type', '')!r})")
            tmp = dest.with_suffix(dest.suffix + ".part")
            tmp.write_bytes(response.content)
            tmp.replace(dest)
            return
        except (httpx.HTTPError, ValueError) as exc:
            last = exc
            if attempt < RETRIES:
                time.sleep(PAUSE_S)
    raise RuntimeError(f"{url} failed after {RETRIES + 1} attempts: {last}")


def main() -> int:
    raw_dir = get_settings().data_root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    failed: list[str] = []
    with httpx.Client(timeout=TIMEOUT_S, headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client:
        for name, url in PDFS.items():
            dest = raw_dir / name
            if dest.exists() and dest.stat().st_size > 0 and is_pdf(dest):
                print(f"{name}: present, {dest.stat().st_size:,} bytes")
                continue
            try:
                download(client, url, dest)
            except RuntimeError as exc:
                print(f"{name}: FAILED: {exc}", file=sys.stderr)
                failed.append(name)
                continue
            print(f"{name}: downloaded, {dest.stat().st_size:,} bytes")
    if failed:
        print(f"missing in {raw_dir}: {', '.join(failed)} (save them from a browser)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
