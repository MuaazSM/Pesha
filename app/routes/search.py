"""POST /api/search."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.models import MSG_BUSY, ApiProblem, SearchRequest, SearchResponse
from app.ratelimit import client_address
from app.state import Runtime, get_runtime

router = APIRouter()


def enforce_rate_limit(request: Request, runtime: Runtime = Depends(get_runtime)) -> None:
    address = client_address(request, runtime.settings.trust_proxy)
    if not runtime.limiter.allow(address):
        raise ApiProblem(429, "rate_limited", MSG_BUSY)


@router.post("/api/search", response_model=SearchResponse, dependencies=[Depends(enforce_rate_limit)])
def search(body: SearchRequest, runtime: Runtime = Depends(get_runtime)) -> dict:
    limit = runtime.settings.max_query_chars
    if len(body.q) > limit:
        raise ApiProblem(400, "bad_request", f"q is longer than {limit} characters")
    return runtime.service.search(body.q, body.compare)
