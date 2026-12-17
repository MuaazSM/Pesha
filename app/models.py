"""Request and response models (PRD App. D), the API error type and the one server-side user string."""
from __future__ import annotations

from pydantic import BaseModel

# PRD App. D, MSG_BUSY (English). Notices and banners travel as keys; the site shows the text.
MSG_BUSY = "Too many searches from this connection. Wait a minute and try again."


class ApiProblem(Exception):
    """An error the API reports as {"error": {"code", "message"}} with this HTTP status."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error_body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


class SearchRequest(BaseModel):
    q: str
    compare: bool = False


class QueryInfo(BaseModel):
    raw: str
    normalized: str
    script: str


class Score(BaseModel):
    dense: float | None
    rrf: float | None


class EshramRole(BaseModel):
    job_role: str
    sector: str


class OccupationHit(BaseModel):
    code: str
    title: str
    dense: float | None
    has_description: bool
    is_catchall: bool
    eshram: EshramRole | None = None


class Evidence(BaseModel):
    view: str  # title | desc | family | hi | keyword
    text: str


class EshramCode(BaseModel):
    """One occupation of the family on the e-Shram list (display only; never used in ranking).

    `title` is the NCO-2015 title; `job_role` and `sector` as published by e-Shram."""
    code: str
    title: str
    job_role: str
    sector: str


class FamilyResult(BaseModel):
    rank: int
    family_code: str
    family_title: str
    division_code: str
    division_title: str
    score: Score
    dense_rank: int | None
    bm25_rank: int | None
    occupations: list[OccupationHit]
    n_occupations: int
    is_catchall: bool
    evidence: Evidence
    eshram_codes: list[EshramCode] = []  # code ascending; empty when none of the family is listed


class Timing(BaseModel):
    embed: int
    search: int
    total: int


class SearchResponse(BaseModel):
    query: QueryInfo
    state: str
    notice: str | None
    banners: list[str]
    embed_source: str
    results: list[FamilyResult]
    keyword_results: list[FamilyResult] | None
    timing_ms: Timing
