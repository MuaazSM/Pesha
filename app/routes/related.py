"""GET /api/related/{family_code}: the five families closest in meaning (stored vectors only; no model call)."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.models import ApiProblem
from app.search.related import related_families
from app.state import Runtime, get_runtime

router = APIRouter()


@router.get("/api/related/{family_code}")
def related(family_code: str, runtime: Runtime = Depends(get_runtime)) -> dict:
    items = related_families(runtime.index, family_code)
    if items is None:
        raise ApiProblem(404, "not_found", f"no family with code {family_code}")
    return {"family_code": family_code, "related": items}
