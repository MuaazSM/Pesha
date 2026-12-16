"""GET /api/occupation/{code} returns the qualification packs of the record unchanged."""
from __future__ import annotations

import json
import shutil

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.settings import get_settings, reset_settings
from app.state import build_runtime, get_runtime
from tests.conftest import FIXTURES, StubEmbedder

PACKS = [
    {"qp_nos_reference": "ABC/Q0101", "qp_nos_name": "Lay bricks", "nsqf_level": "4"},
    {"qp_nos_reference": "ABC/Q0102", "qp_nos_name": "Set stone", "nsqf_level": "#N/A"},
    {"qp_nos_reference": "ABC/Q0103", "qp_nos_name": "Mix mortar"},
]
CODE = "9001.0100"


@pytest.fixture
def client(tmp_path, monkeypatch):
    root = tmp_path / "fixtures"
    shutil.copytree(FIXTURES, root)
    path = root / "data" / "processed" / "occupations.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        if row["code"] == CODE:
            row["qp"] = PACKS
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setenv("NCO_DATA_ROOT", str(root))
    reset_settings()
    runtime = build_runtime(get_settings(), api=StubEmbedder(root))
    app.dependency_overrides[get_runtime] = lambda: runtime
    yield TestClient(app)
    app.dependency_overrides.clear()
    reset_settings()


def test_packs_are_returned_unchanged(client):
    body = client.get(f"/api/occupation/{CODE}").json()
    assert body["qp"] == PACKS


def test_occupation_without_packs_returns_empty_list(client):
    body = client.get("/api/occupation/9001.0200").json()
    assert body["qp"] == []
