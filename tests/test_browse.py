"""GET /api/browse against the fixture index (division 9, families 9001-9006)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.settings import get_settings
from app.state import build_runtime, get_runtime


@pytest.fixture
def client(stub_embedder):
    runtime = build_runtime(get_settings(), api=stub_embedder)
    app.dependency_overrides[get_runtime] = lambda: runtime
    yield TestClient(app), runtime
    app.dependency_overrides.clear()


def test_no_arguments_lists_divisions(client):
    http, runtime = client
    body = http.get("/api/browse").json()
    assert body["level"] == "division"
    assert body["trail"] == []
    assert body["items"] == [{"code": "9", "title": "Fixture Division", "n": len(runtime.index.families)}]


def test_division_lists_its_families(client):
    http, _ = client
    body = http.get("/api/browse", params={"division": "9"}).json()
    assert body["level"] == "family"
    assert body["trail"] == [{"code": "9", "title": "Fixture Division"}]
    assert [item["code"] for item in body["items"]] == [f"900{i}" for i in range(1, 7)]
    assert body["items"][0] == {"code": "9001", "title": "Fixture Bricklayers", "n": 5}
    assert all(set(item) == {"code", "title", "n"} for item in body["items"])


def test_family_lists_its_occupations(client):
    http, runtime = client
    body = http.get("/api/browse", params={"family": "9001"}).json()
    assert body["level"] == "occupation"
    assert body["trail"] == [{"code": "9", "title": "Fixture Division"}, {"code": "9001", "title": "Fixture Bricklayers"}]
    assert [item["code"] for item in body["items"]] == [f"9001.0{i}00" for i in range(1, 6)]
    first = body["items"][0]
    assert first["title"] == "Brick Mason"
    assert first["n"] == 0
    assert first["has_description"] == bool(runtime.index.occupations[runtime.index.occ_index["9001.0100"]]["description"])


def test_family_wins_over_division_and_empty_values_are_absent(client):
    http, _ = client
    both = http.get("/api/browse", params={"division": "9", "family": "9002"}).json()
    assert both["level"] == "occupation" and both["trail"][1]["code"] == "9002"
    empty = http.get("/api/browse?division=&family=").json()
    assert empty["level"] == "division"


@pytest.mark.parametrize("params", [{"division": "8"}, {"family": "0000"}, {"division": "9", "family": "9999"}])
def test_unknown_codes_are_404(client, params):
    http, _ = client
    response = http.get("/api/browse", params=params)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
