"""Settings: config/config.toml (flattened), thresholds.json and environment variables.

The API key is read from the environment only and is never logged or returned.
"""
from __future__ import annotations

import json
import os
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

VALID_BACKENDS = ("api", "cache", "none")


@dataclass(frozen=True)
class Settings:
    # [embed]
    model: str
    revision: str
    q_instr: str
    q_instr_alt: str
    dims: int
    max_length: int
    batch: int
    concurrency: int
    timeout_s: int
    query_timeout_s: int
    query_retries: int
    # [search]
    rrf_k: int
    top_n: int
    w_dense: float
    w_bm25: float
    k_families: int
    k_occupations: int
    bm25_k1: float
    bm25_b: float
    max_query_chars: int
    rate_per_minute: int
    rate_per_day: int
    # [web]
    example_query: str
    # thresholds.json
    t_low: float
    calibrated: bool
    # environment
    api_base: str
    api_key: str
    api_model: str
    api_auth_header: str
    embed_backend: str
    service_url: str
    trust_proxy: bool
    data_root: Path
    # [search] lexical_eshram: append e-Shram job roles to the BM25 documents (absent from a config means false)
    lexical_eshram: bool = False
    # VAR_DIR: where run-time files (confirmations) are written; defaults to <data_root>/var. A host with a
    # read-only project directory (Vercel) sets it to a writable path such as /tmp/pesha.
    var_dir: Path | None = None

    def __repr__(self) -> str:  # never print the key
        return f"Settings(data_root={self.data_root!s}, embed_backend={self.embed_backend!r}, api_key_present={bool(self.api_key)})"


def _env(name: str, default: str = "") -> str:
    value = os.environ.get(name, "")
    return value.strip() if value.strip() else default


def _flatten(config: dict) -> dict:
    flat: dict = {}
    for section in ("embed", "search", "web"):
        for key, value in config.get(section, {}).items():
            flat[key] = value
    return flat


def _load(data_root: Path) -> Settings:
    config_path = data_root / "config" / "config.toml"
    if not config_path.exists():
        config_path = ROOT / "config" / "config.toml"
    with config_path.open("rb") as fh:
        flat = _flatten(tomllib.load(fh))
    thresholds_path = data_root / "config" / "thresholds.json"
    thresholds = json.loads(thresholds_path.read_text(encoding="utf-8")) if thresholds_path.exists() else {}
    backend = _env("EMBED_BACKEND", "api").lower()
    if backend not in VALID_BACKENDS:
        raise ValueError(f"EMBED_BACKEND must be one of {VALID_BACKENDS}, got {backend!r}")
    return Settings(
        **flat,
        t_low=float(thresholds.get("T_low", 0.0)),
        calibrated=bool(thresholds.get("calibrated", False)),
        api_base=_env("PARAM2_API_BASE"),
        api_key=_env("PARAM2_API_KEY"),
        api_model=_env("PARAM2_API_MODEL"),
        api_auth_header=_env("PARAM2_API_AUTH_HEADER", "Authorization"),
        embed_backend=backend,
        service_url=_env("SERVICE_URL", "http://localhost:7860"),
        trust_proxy=_env("TRUST_PROXY").lower() in ("1", "true", "yes"),
        data_root=data_root,
        var_dir=Path(_env("VAR_DIR")) if _env("VAR_DIR") else None,
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    data_root = Path(_env("NCO_DATA_ROOT", str(ROOT))).resolve()
    return _load(data_root)


def reset_settings() -> None:
    get_settings.cache_clear()
