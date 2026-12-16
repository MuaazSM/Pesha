"""GET /api/occupation/{code}: the record plus its family's description."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.models import ApiProblem
from app.state import Runtime, get_runtime

router = APIRouter()


@router.get("/api/occupation/{code}")
def occupation(code: str, runtime: Runtime = Depends(get_runtime)) -> dict:
    ix = runtime.index
    position = ix.occ_index.get(code)
    if position is None:
        raise ApiProblem(404, "not_found", f"no occupation with code {code}")
    record = ix.occupations[position]
    family = ix.families[ix.family_index[record["family_code"]]]
    return {**record, "family_description": family.get("description", "")}
