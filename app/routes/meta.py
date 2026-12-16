"""GET /api/health (never calls the model API) and GET /api/eval (the committed report)."""
from __future__ import annotations

import json
import os

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.models import ApiProblem
from app.state import Runtime, get_runtime

router = APIRouter()


@router.get("/api/health")
def health(runtime: Runtime = Depends(get_runtime)) -> dict:
    s, ix = runtime.settings, runtime.index
    return {
        "status": "ok",
        "version": os.environ.get("APP_VERSION", "").strip() or "dev",
        "embed_backend": s.embed_backend,
        "api_key_present": bool(s.api_key),
        "cache_entries": len(runtime.cache),
        "index": {"rows": ix.rows, "occupations": len(ix.occupations), "families": len(ix.families)},
        "calibrated": s.calibrated,
        "example_query": s.example_query,
    }


@router.get("/api/eval")
def evaluation(runtime: Runtime = Depends(get_runtime)) -> JSONResponse:
    path = runtime.settings.data_root / "reports" / "eval.json"
    if not path.is_file():
        raise ApiProblem(404, "not_found", "reports/eval.json is not present")
    try:
        return JSONResponse(json.loads(path.read_text(encoding="utf-8")))
    except ValueError:
        raise ApiProblem(500, "internal", "reports/eval.json is not valid JSON") from None
