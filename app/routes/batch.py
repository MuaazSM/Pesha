"""POST /api/batch: code many descriptions at once (one line each), ranked exactly as /api/search ranks them.

Model use is still C2: each line is normalised as /api/search normalises it, cached texts come from the query
cache, and every cache miss in the request goes through the embedder chain in batches. If the API fails, the
affected lines get keyword-only results, as /api/search does in its degraded state.

Rate limit: one batch request counts as ceil(n_nonempty / 10) searches against the same per-address limiter
/api/search uses, where n_nonempty is the number of lines that are not empty after normalising. Over the limit,
the answer is the same 429 as /api/search. A request with no non-empty line costs nothing.

The lines are never logged.
"""
from __future__ import annotations

import math
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.models import MSG_BUSY, ApiProblem, FamilyResult
from app.ratelimit import client_address
from app.search.normalize import normalize
from app.state import Runtime, get_runtime

router = APIRouter()

MAX_LINES = 200
LINES_PER_SEARCH = 10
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


class BatchResponse(BaseModel):
    rows: list[BatchRow]
    n_ok: int
    n_check: int


def search_cost(lines: list[str], max_chars: int) -> int:
    """Searches one batch counts as: ceil(non-empty lines after normalising / 10)."""
    nonempty = sum(1 for line in lines if normalize(line, max_chars))
    return math.ceil(nonempty / LINES_PER_SEARCH)


def charge(request: Request, runtime: Runtime, cost: int) -> None:
    address = client_address(request, runtime.settings.trust_proxy)
    for _ in range(cost):
        if not runtime.limiter.allow(address):
            raise ApiProblem(429, "rate_limited", MSG_BUSY)


def to_row(line: int, text: str, answer: dict) -> dict:
    status = _STATUS[answer["state"]]
    if status == "skipped":
        source = None
    else:
        source = "keyword" if answer["embed_source"] == "none" else answer["embed_source"]
    return {"line": line, "text": text, "status": status, "embed_source": source,
            "families": answer["results"][:FAMILIES_PER_ROW]}


@router.post("/api/batch", response_model=BatchResponse)
def batch(body: BatchRequest, request: Request, runtime: Runtime = Depends(get_runtime)) -> dict:
    if len(body.lines) > MAX_LINES:
        raise ApiProblem(400, "too_many", f"lines has more than {MAX_LINES} items")
    charge(request, runtime, search_cost(body.lines, runtime.settings.max_query_chars))
    answers = runtime.service.search_many(body.lines)
    rows = [to_row(i, text, answer) for i, (text, answer) in enumerate(zip(body.lines, answers), start=1)]
    return {"rows": rows,
            "n_ok": sum(1 for row in rows if row["status"] == "ok"),
            "n_check": sum(1 for row in rows if row["status"] in ("low", "degraded"))}
