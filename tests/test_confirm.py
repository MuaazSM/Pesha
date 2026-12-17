"""POST /api/confirm appends one line to var/confirmed.jsonl under the data root; nothing else changes."""
from __future__ import annotations

import dataclasses
import json
import shutil

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.settings import get_settings, reset_settings
from app.state import build_runtime, get_runtime
from tests.conftest import FIXTURES, StubEmbedder

CODE = "9001.0100"


@pytest.fixture
def root(tmp_path, monkeypatch):
    target = tmp_path / "fixtures"
    shutil.copytree(FIXTURES, target)
    monkeypatch.setenv("NCO_DATA_ROOT", str(target))
    reset_settings()
    return target


@pytest.fixture
def client(root):
    runtime = build_runtime(get_settings(), api=StubEmbedder(root))
    app.dependency_overrides[get_runtime] = lambda: runtime
    yield TestClient(app)
    app.dependency_overrides.clear()
    reset_settings()


def _lines(root):
    path = root / "var" / "confirmed.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_confirm_appends_one_line_and_creates_folder(client, root):
    assert not (root / "var").exists()
    response = client.post("/api/confirm", json={"q": "  mistri   kaam ", "code": CODE})
    assert response.status_code == 200
    rows = _lines(root)
    assert len(rows) == 1
    assert set(rows[0]) == {"ts", "q", "code", "script"}
    assert rows[0]["q"] == "mistri kaam"
    assert rows[0]["code"] == CODE
    assert rows[0]["script"] == "latin"
    assert len(rows[0]["ts"]) == 20 and rows[0]["ts"].endswith("Z")


def test_confirm_appends_and_keeps_devanagari_unescaped(client, root):
    client.post("/api/confirm", json={"q": "राजमिस्त्री", "code": CODE})
    client.post("/api/confirm", json={"q": "bricklayer", "code": CODE})
    text = (root / "var" / "confirmed.jsonl").read_text(encoding="utf-8")
    assert "राजमिस्त्री" in text and "\\u" not in text
    rows = _lines(root)
    assert [r["script"] for r in rows] == ["devanagari", "latin"]


def test_unknown_code_is_404_and_writes_nothing(client, root):
    response = client.post("/api/confirm", json={"q": "mason", "code": "0000.0000"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
    assert not (root / "var" / "confirmed.jsonl").exists()


def test_empty_query_and_bad_body_are_400(client, root):
    assert client.post("/api/confirm", json={"q": "   ", "code": CODE}).status_code == 400
    assert client.post("/api/confirm", json={"code": CODE}).status_code == 400
    assert not (root / "var" / "confirmed.jsonl").exists()


def test_query_is_capped_at_max_query_chars(client, root):
    limit = get_settings().max_query_chars
    client.post("/api/confirm", json={"q": "a" * (limit + 50), "code": CODE})
    assert len(_lines(root)[0]["q"]) == limit


def test_over_limit_is_429(root):
    settings = dataclasses.replace(get_settings(), rate_per_minute=1)
    runtime = build_runtime(settings, api=StubEmbedder(root))
    app.dependency_overrides[get_runtime] = lambda: runtime
    try:
        http = TestClient(app)
        assert http.post("/api/confirm", json={"q": "mason", "code": CODE}).status_code == 200
        assert http.post("/api/confirm", json={"q": "mason", "code": CODE}).status_code == 429
    finally:
        app.dependency_overrides.clear()
        reset_settings()


def test_confirmation_goes_to_var_dir_when_set(tmp_path):
    from app.routes.confirm import confirmed_path
    assert confirmed_path(tmp_path / "root") == tmp_path / "root" / "var" / "confirmed.jsonl"
    assert confirmed_path(tmp_path / "root", tmp_path / "w") == tmp_path / "w" / "confirmed.jsonl"
