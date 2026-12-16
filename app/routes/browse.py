"""GET /api/browse: the list as published, one level at a time (division > family > occupation)."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.models import ApiProblem
from app.state import Index, Runtime, get_runtime

router = APIRouter()


def _divisions(ix: Index) -> list[dict]:
    """Division code is the first digit of the family code; titles are the records' own `division_title`."""
    titles: dict[str, str] = {}
    counts: dict[str, int] = {}
    for family in ix.families:
        code = family["division_code"]
        titles.setdefault(code, family["division_title"])
        counts[code] = counts.get(code, 0) + 1
    return [{"code": code, "title": titles[code], "n": counts[code]} for code in sorted(titles)]


def _division_title(ix: Index, division: str) -> str:
    for item in _divisions(ix):
        if item["code"] == division:
            return item["title"]
    raise ApiProblem(404, "not_found", f"no division with code {division}")


def _families_of(ix: Index, division: str) -> list[dict]:
    return [{"code": f["code"], "title": f["title"], "n": len(ix.family_occs[ix.family_index[f["code"]]])}
            for f in ix.families if f["division_code"] == division]


def _occupations_of(ix: Index, family: str) -> list[dict]:
    return [{"code": o["code"], "title": o["title"], "n": 0, "has_description": bool(o.get("description"))}
            for o in (ix.occupations[i] for i in ix.family_occs[ix.family_index[family]])]


@router.get("/api/browse")
def browse(division: str = "", family: str = "", runtime: Runtime = Depends(get_runtime)) -> dict:
    """No arguments: divisions. `division`: its families. `family`: its occupations (wins if both are given).

    `trail` is the chain of ancestors of the listed level, each `{code, title}`; `items` are the children.
    """
    ix = runtime.index
    if family:
        position = ix.family_index.get(family)
        if position is None:
            raise ApiProblem(404, "not_found", f"no family with code {family}")
        record = ix.families[position]
        trail = [{"code": record["division_code"], "title": record["division_title"]},
                 {"code": record["code"], "title": record["title"]}]
        return {"level": "occupation", "trail": trail, "items": _occupations_of(ix, family)}
    if division:
        trail = [{"code": division, "title": _division_title(ix, division)}]
        return {"level": "family", "trail": trail, "items": _families_of(ix, division)}
    return {"level": "division", "trail": [], "items": _divisions(ix)}
