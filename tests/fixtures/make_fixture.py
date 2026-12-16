"""Build the tiny synthetic test index under tests/fixtures/ (run: python tests/fixtures/make_fixture.py).

6 families (9001-9006), 5 occupations each, 64-dim seeded random unit vectors (seed 7).
Views: `title` per occupation, `family` per family, one `hi` view for family 9001 (in_eval false).
All titles here are synthetic test data, not NCO records.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from app.embed.base import cache_key, normalize_rows  # noqa: E402

DIMS = 64
SEED = 7
CACHED_QUERY = "cached fixture query"

FAMILIES = {
    "9001": ("Fixture Bricklayers", ["Brick Mason", "Stone Setter", "Wall Builder", "Chimney Builder", "Block Layer"], "राजमिस्त्री"),
    "9002": ("Fixture Tailors", ["Garment Stitcher", "Dress Cutter", "Hat Maker", "Fur Sewer", "Alteration Worker"], ""),
    "9003": ("Fixture Farm Labourers", ["Field Hand", "Harvest Picker", "Paddy Planter", "Weeding Labourer", "Seed Sower"], ""),
    "9004": ("Fixture Electricians", ["House Wireman", "Panel Fitter", "Cable Jointer", "Lamp Repairer", "Meter Installer"], ""),
    "9005": ("Fixture Cleaners", ["Floor Sweeper", "Window Washer", "Dish Cleaner", "Toilet Cleaner", "Office Duster"], ""),
    "9006": ("Fixture Guards", ["Night Watchman", "Gate Keeper", "Patrol Guard", "Bank Guard", "Store Detective"], ""),
}
DIVISION = ("9", "Fixture Division")


def sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def build_records() -> tuple[list[dict], list[dict]]:
    occupations, families = [], []
    for fam_code, (fam_title, occ_titles, title_hi) in FAMILIES.items():
        for i, occ_title in enumerate(occ_titles, start=1):
            occupations.append({
                "code": f"{fam_code}.{i:02d}00", "title": occ_title, "nco2004": "",
                "division_code": DIVISION[0], "division_title": DIVISION[1],
                "group_code": fam_code[:3], "group_title": "Fixture Group",
                "family_code": fam_code, "family_title": fam_title,
                "description": "", "qp": [], "is_catchall": False,
            })
        families.append({
            "code": fam_code, "title": fam_title, "description": "",
            "division_code": DIVISION[0], "division_title": DIVISION[1],
            "title_hi": title_hi, "n_occupations": len(occ_titles),
        })
    return occupations, families


def build_texts(occupations: list[dict], families: list[dict]) -> list[dict]:
    texts = []
    for occ in occupations:
        text = f"{occ['title']}. {occ['family_title']}."
        texts.append({"text_sha1": sha1(text), "text": text, "level": "occupation", "target": occ["code"],
                      "family": occ["family_code"], "view": "title", "in_eval": True})
    for fam in families:
        text = f"{fam['title']}."
        texts.append({"text_sha1": sha1(text), "text": text, "level": "family", "target": fam["code"],
                      "family": fam["code"], "view": "family", "in_eval": True})
        if fam["title_hi"]:
            text = fam["title_hi"]
            texts.append({"text_sha1": sha1(text), "text": text, "level": "family", "target": fam["code"],
                          "family": fam["code"], "view": "hi", "in_eval": False})
    return texts


def read_q_instr() -> str:
    config = (HERE / "config" / "config.toml").read_text(encoding="utf-8")
    match = re.search(r'^q_instr\s*=\s*"(.*)"', config, flags=re.MULTILINE)
    if not match:
        raise SystemExit("q_instr not found in fixture config.toml")
    return match.group(1)


def write_fixture_config() -> None:
    """Copy the repository config with dims set to the fixture width."""
    config = (ROOT / "config" / "config.toml").read_text(encoding="utf-8")
    config = re.sub(r"^dims = \d+", f"dims = {DIMS}", config, flags=re.MULTILINE)
    (HERE / "config").mkdir(parents=True, exist_ok=True)
    (HERE / "config" / "config.toml").write_text(config, encoding="utf-8")
    thresholds = {"calibrated": True, "T_low": 0.1, "n_dev": None}
    (HERE / "config" / "thresholds.json").write_text(json.dumps(thresholds) + "\n", encoding="utf-8")


def main() -> None:
    rng = np.random.default_rng(SEED)
    occupations, families = build_records()
    texts = build_texts(occupations, families)

    write_jsonl(HERE / "data" / "processed" / "occupations.jsonl", occupations)
    write_jsonl(HERE / "data" / "processed" / "families.jsonl", families)
    write_jsonl(HERE / "index" / "texts.jsonl", texts)

    vectors = normalize_rows(rng.standard_normal((len(texts), DIMS)))
    np.save(HERE / "index" / "vectors.f16.npy", vectors.astype(np.float16))
    meta = [{"row": i, **{k: v for k, v in t.items() if k != "text"}} for i, t in enumerate(texts)]
    write_jsonl(HERE / "index" / "vector_meta.jsonl", meta)

    write_fixture_config()
    q_instr = read_q_instr()
    qvec = normalize_rows(rng.standard_normal((1, DIMS)))
    (HERE / "eval").mkdir(exist_ok=True)
    np.save(HERE / "eval" / "query_vectors.f16.npy", qvec.astype(np.float16))
    write_jsonl(HERE / "eval" / "query_meta.jsonl", [{
        "row": 0, "key": cache_key(CACHED_QUERY, q_instr), "text": CACHED_QUERY,
        "instruction": q_instr, "set": "demo",
    }])
    print(f"occupations {len(occupations)}, families {len(families)}, index rows {len(texts)}, dims {DIMS}, cached queries 1")


if __name__ == "__main__":
    main()
