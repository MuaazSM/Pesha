"""POST /api/confirm: append the query and the occupation a person chose to var/confirmed.jsonl (PRD §3 A8).

The log is never read back and never used in ranking: no database, no memory, no feedback into results.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.models import ApiProblem
from app.routes.search import enforce_rate_limit
from app.search.normalize import detect_script, normalize
from app.state import Runtime, get_runtime

router = APIRouter()

_write_lock = threading.Lock()


class ConfirmRequest(BaseModel):
    q: str
    code: str


def confirmed_path(data_root: Path, var_dir: Path | None = None) -> Path:
    return (var_dir or data_root / "var") / "confirmed.jsonl"


def append_confirmation(path: Path, row: dict) -> None:
    line = json.dumps(row, ensure_ascii=False) + "\n"
    with _write_lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(line)


@router.post("/api/confirm", dependencies=[Depends(enforce_rate_limit)])
def confirm(body: ConfirmRequest, runtime: Runtime = Depends(get_runtime)) -> dict:
    if body.code not in runtime.index.occ_index:
        raise ApiProblem(404, "not_found", f"no occupation with code {body.code}")
    q = normalize(body.q, runtime.settings.max_query_chars)
    if not q:
        raise ApiProblem(400, "bad_request", "q is empty")
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    row = {"ts": ts, "q": q, "code": body.code, "script": detect_script(q)}
    append_confirmation(confirmed_path(runtime.settings.data_root, runtime.settings.var_dir), row)
    return {"ok": True}
