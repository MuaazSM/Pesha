"""The /api routes against the fixture index with the stub embedder (no network, no key)."""
from __future__ import annotations

import dataclasses
import json
import shutil

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.settings import get_settings, reset_settings
from app.state import build_runtime, get_runtime
from tests.conftest import FIXTURES

CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data:; font-src 'self'; connect-src 'self'")


def make_client(runtime):
    app.dependency_overrides[get_runtime] = lambda: runtime
    return TestClient(app)


@pytest.fixture
def client(stub_embedder):
    yield make_client(build_runtime(get_settings(), api=stub_embedder))
    app.dependency_overrides.clear()


def post(client, q, compare=False):
    return client.post("/api/search", json={"q": q, "compare": compare})


def test_ok_puts_the_matching_family_first(client):
    response = post(client, "occ:9003.0200")
    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "ok"
    assert body["notice"] is None
    assert body["embed_source"] == "api"
    assert body["results"][0]["family_code"] == "9003"
    assert body["results"][0]["occupations"][0]["code"] == "9003.0200"
    assert len(body["results"]) == 5
    assert all(len(card["occupations"]) <= 3 for card in body["results"])
    assert body["keyword_results"] is None
    assert set(body) == {"query", "state", "notice", "banners", "embed_source", "results", "keyword_results", "timing_ms"}
    assert set(body["results"][0]) == {"rank", "family_code", "family_title", "division_code", "division_title",
                                       "score", "dense_rank", "bm25_rank", "occupations", "n_occupations"}
    assert set(body["timing_ms"]) == {"embed", "search", "total"}


def test_low_when_threshold_is_raised(stub_embedder):
    settings = dataclasses.replace(get_settings(), t_low=0.99)
    client = make_client(build_runtime(settings, api=stub_embedder))
    try:
        body = post(client, "something nobody wrote down").json()
    finally:
        app.dependency_overrides.clear()
    assert body["state"] == "low"
    assert body["notice"] == "MSG_LOW"
    assert len(body["results"]) == 5


def test_empty_makes_no_model_call(client, stub_embedder):
    body = post(client, " a ").json()
    assert body["state"] == "empty"
    assert body["notice"] == "MSG_EMPTY"
    assert body["results"] == []
    assert body["embed_source"] == "none"
    assert stub_embedder.calls == []


def test_compare_returns_keyword_results(client):
    body = post(client, "brick mason", compare=True).json()
    assert body["keyword_results"][0]["family_code"] == "9001"
    assert body["keyword_results"][0]["score"]["dense"] is None
    assert body["keyword_results"][0]["bm25_rank"] == 1
    assert body["results"][0]["score"]["dense"] is not None


def test_unmeasured_script_banner(client):
    assert post(client, "வேலை செய்பவர்").json()["banners"] == ["MSG_UNMEASURED"]
    assert post(client, "brick mason").json()["banners"] == []
    assert post(client, "राजमिस्त्री").json()["banners"] == []


def test_query_over_the_cap_is_rejected(client):
    response = post(client, "x" * 501)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "bad_request"


def test_malformed_body_is_400(client):
    response = client.post("/api/search", json={"compare": True})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "bad_request"


def test_occupation_found_and_missing(client):
    found = client.get("/api/occupation/9002.0300")
    assert found.status_code == 200
    body = found.json()
    assert body["title"] == "Hat Maker"
    assert "family_description" in body
    missing = client.get("/api/occupation/0000.0000")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"
    assert set(missing.json()["error"]) == {"code", "message"}


def test_unknown_api_path_uses_the_error_shape(client):
    response = client.get("/api/nothing-here")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_health_fields(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["example_query"] == "press wala"
    assert body["index"] == {"rows": 37, "occupations": 30, "families": 6}
    assert body["cache_entries"] == 1
    assert body["calibrated"] is True
    assert {"version", "embed_backend", "api_key_present"} <= set(body)


def test_eval_present_and_absent(monkeypatch, tmp_path, client):
    assert client.get("/api/eval").status_code == 404
    assert client.get("/api/eval").json()["error"]["code"] == "not_found"

    root = tmp_path / "root"
    shutil.copytree(FIXTURES, root)
    (root / "reports").mkdir()
    (root / "reports" / "eval.json").write_text(json.dumps({"test_only": True}), encoding="utf-8")
    monkeypatch.setenv("NCO_DATA_ROOT", str(root))
    reset_settings()
    other = make_client(build_runtime(get_settings()))
    response = other.get("/api/eval")
    assert response.status_code == 200
    assert response.json() == {"test_only": True}


def test_csp_header_is_exact_on_every_response(client):
    for response in (client.get("/api/health"), post(client, "brick"), client.get("/api/occupation/nope"),
                     client.get("/not-a-page")):
        assert response.headers["content-security-policy"] == CSP
