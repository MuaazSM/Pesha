"""POST /api/batch: code many descriptions at once (one line each), ranked exactly as /api/search ranks them.

Model use is still C2: each line is normalised as /api/search normalises it, cached texts come from the query
cache, and every cache miss in the request goes through the embedder chain in batches. If the API fails, the
affected lines get keyword-only results, as /api/search does in its degraded state.

Limits, checked in this order before anything is normalised, looked up or embedded:
- more than 200 lines: 400 `too_many`;
- any raw line longer than 2000 characters: 400 `too_long`;
- any line longer than `max_query_chars` (500), measured on the raw line exactly as /api/search measures `q`:
  400 `too_long`. The message lists the 1-based line numbers, never the text.

Rate limit: a batch costs the API embeddings it can spend, max(1, misses), where misses is the number of distinct
normalised lines that are searchable and not in the query cache (the chain embeds each distinct miss once).
The cost is charged at once (all or nothing) against the same per-address limiter /api/search uses, so the
per-day budget is shared; the per-minute window for a batch is max(rate_per_minute, 200). Over the limit, the
answer is the same 429 as /api/search and nothing is embedded.

The lines are never logged.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.models import MSG_BUSY, ApiProblem, EshramCode, FamilyResult
from app.ratelimit import client_address
from app.search.normalize import normalize, query_ok
from app.state import Runtime, get_runtime

router = APIRouter()

MAX_LINES = 200
MAX_RAW_LINE_CHARS = 2000
BATCH_PER_MINUTE = 200
FAMILIES_PER_ROW = 3

# The search state of a line -> its batch status. "loading" is keyword-only, like "degraded".
_STATUS = {"ok": "ok", "low": "low", "degraded": "degraded", "loading": "degraded", "empty": "skipped"}


class BatchRequest(BaseModel):
    lines: list[str]


class BatchRow(BaseModel):
    line: int
    text: str
    status: Literal["ok", "low", "degraded", "skipped"]
    embed_source: Literal["api", "cache", "keyword"] | None
    families: list[FamilyResult]
    eshram_codes: list[EshramCode]  # the top family's eshram_codes; empty when skipped or none is listed


class BatchResponse(BaseModel):
    rows: list[BatchRow]
    n_ok: int
    n_check: int


def check_lengths(lines: list[str], max_chars: int) -> None:
    """400 too_many / too_long before any processing; too_long names the 1-based line numbers only."""
    if len(lines) > MAX_LINES:
        raise ApiProblem(400, "too_many", f"lines has more than {MAX_LINES} items")
    for limit in (MAX_RAW_LINE_CHARS, max_chars):
        over = [str(i) for i, line in enumerate(lines, start=1) if len(line) > limit]
        if over:
            raise ApiProblem(400, "too_long", f"lines longer than {limit} characters: {', '.join(over)}")


def api_misses(lines: list[str], runtime: Runtime) -> int:
    """Distinct searchable normalised lines that the query cache does not hold (read-only lookup)."""
    settings = runtime.settings
    texts = {normalize(line, settings.max_query_chars) for line in lines}
    return sum(1 for text in texts if query_ok(text) and runtime.cache.get(text, settings.q_instr) is None)


def batch_cost(lines: list[str], runtime: Runtime) -> int:
    """What one batch is charged: the API embeddings it can spend, at least 1."""
    return max(1, api_misses(lines, runtime))


def charge(request: Request, runtime: Runtime, cost: int) -> None:
    address = client_address(request, runtime.settings.trust_proxy)
    per_minute = max(runtime.settings.rate_per_minute, BATCH_PER_MINUTE)
    if not runtime.limiter.allow_n(address, cost, per_minute=per_minute):
        raise ApiProblem(429, "rate_limited", MSG_BUSY)


def to_row(line: int, text: str, answer: dict) -> dict:
    status = _STATUS[answer["state"]]
    if status == "skipped":
        source = None
    else:
        source = "keyword" if answer["embed_source"] == "none" else answer["embed_source"]
    families = answer["results"][:FAMILIES_PER_ROW]
    return {"line": line, "text": text, "status": status, "embed_source": source, "families": families,
            "eshram_codes": families[0].get("eshram_codes", []) if families else []}


@router.post("/api/batch", response_model=BatchResponse)
def batch(body: BatchRequest, request: Request, runtime: Runtime = Depends(get_runtime)) -> dict:
    check_lengths(body.lines, runtime.settings.max_query_chars)
    charge(request, runtime, batch_cost(body.lines, runtime))
    answers = runtime.service.search_many(body.lines)
    rows = [to_row(i, text, answer) for i, (text, answer) in enumerate(zip(body.lines, answers), start=1)]
    return {"rows": rows,
            "n_ok": sum(1 for row in rows if row["status"] == "ok"),
            "n_check": sum(1 for row in rows if row["status"] in ("low", "degraded"))}
