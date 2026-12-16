"""POST /api/batch against the fixture index with the stub embedder (no network, no key)."""
from __future__ import annotations

import dataclasses

import pytest
from fastapi.testclient import TestClient

from app.embed.api import ApiError
from app.main import app
from app.models import MSG_BUSY
from app.routes.batch import search_cost
from app.settings import get_settings
from app.state import build_runtime, get_runtime

CACHED = "cached fixture query"
LINES = ["occ:9003.0200", "brick mason", "occ:9001.0100", "zzzz qqqq", "stone setter", CACHED]


def make_client(runtime) -> TestClient:
    app.dependency_overrides[get_runtime] = lambda: runtime
    return TestClient(app)


@pytest.fixture
def client(stub_embedder):
    yield make_client(build_runtime(get_settings(), api=stub_embedder))
    app.dependency_overrides.clear()


def batch(client, lines, headers=None):
    return client.post("/api/batch", json={"lines": lines}, headers=headers or {})


def test_shape_and_statuses(client):
    response = batch(client, ["occ:9003.0200", "   ", CACHED])
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"rows", "n_ok", "n_check"}
    rows = body["rows"]
    assert [row["line"] for row in rows] == [1, 2, 3]
    assert [row["text"] for row in rows] == ["occ:9003.0200", "   ", CACHED]
    assert set(rows[0]) == {"line", "text", "status", "embed_source", "families"}
    assert rows[0]["status"] == "ok" and rows[0]["embed_source"] == "api"
    assert rows[0]["families"][0]["family_code"] == "9003"
    assert rows[0]["families"][0]["occupations"][0]["code"] == "9003.0200"
    assert len(rows[0]["families"]) == 3
    assert set(rows[0]["families"][0]) == {"rank", "family_code", "family_title", "division_code", "division_title",
                                           "score", "dense_rank", "bm25_rank", "occupations", "n_occupations",
                                           "is_catchall", "evidence"}
    assert rows[2]["embed_source"] == "cache"
    counted = [row["status"] for row in rows]
    assert body["n_ok"] == counted.count("ok")
    assert body["n_check"] == counted.count("low") + counted.count("degraded")


def test_low_rows_count_as_check(stub_embedder):
    client = make_client(build_runtime(dataclasses.replace(get_settings(), t_low=0.99), api=stub_embedder))
    try:
        body = batch(client, ["brick mason", "stone setter", ""]).json()
    finally:
        app.dependency_overrides.clear()
    assert [row["status"] for row in body["rows"]] == ["low", "low", "skipped"]
    assert body["n_ok"] == 0 and body["n_check"] == 2


def test_empty_lines_are_skipped(client):
    rows = batch(client, ["", "  \t ", "brick mason"]).json()["rows"]
    for row in rows[:2]:
        assert row["status"] == "skipped"
        assert row["embed_source"] is None
        assert row["families"] == []
    assert rows[2]["status"] != "skipped"


def test_more_than_200_lines_is_400(client):
    response = batch(client, ["brick mason"] * 201)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "too_many"
    assert set(response.json()["error"]) == {"code", "message"}
    assert batch(client, ["brick mason"] * 200).status_code == 200


def test_bad_body_is_400(client):
    assert batch(client, "not a list").status_code == 400


def test_family_order_equals_search(client):
    rows = batch(client, LINES).json()["rows"]
    for line, row in zip(LINES, rows):
        search = client.post("/api/search", json={"q": line}).json()
        assert [f["family_code"] for f in row["families"]] == [f["family_code"] for f in search["results"][:3]], line
        assert row["families"] == search["results"][:3], line
        assert row["embed_source"] == {"none": "keyword"}.get(search["embed_source"], search["embed_source"])


def test_cache_hits_do_not_call_the_embedder(client, stub_embedder):
    rows = batch(client, [CACHED, "  Cached   FIXTURE query "]).json()["rows"]
    assert [row["embed_source"] for row in rows] == ["cache", "cache"]
    assert stub_embedder.calls == []


def test_misses_are_embedded_in_one_batched_call(client, stub_embedder):
    batch(client, ["occ:9003.0200", CACHED, "brick mason", "", "stone   setter", "brick mason"])
    assert len(stub_embedder.calls) == 1
    texts, instruction = stub_embedder.calls[0]
    assert texts == ["occ:9003.0200", "brick mason", "stone setter"]
    assert instruction == get_settings().q_instr


def test_batches_follow_the_batch_setting(stub_embedder):
    client = make_client(build_runtime(dataclasses.replace(get_settings(), batch=2), api=stub_embedder))
    try:
        batch(client, ["a1 one", "b2 two", "c3 three", "d4 four", "e5 five"])
    finally:
        app.dependency_overrides.clear()
    assert [len(texts) for texts, _ in stub_embedder.calls] == [2, 2, 1]


class FailingApi:
    source = "api"

    def __init__(self):
        self.calls = 0

    def embed(self, texts, instruction):
        self.calls += 1
        raise ApiError("boom", status=503, body="secret body")


def test_degraded_fallback_when_the_embedder_raises(caplog):
    settings = get_settings()
    api = FailingApi()
    client = make_client(build_runtime(settings, api=api))
    try:
        with caplog.at_level("WARNING"):
            rows = batch(client, ["brick mason", CACHED, "zzzz qqqq"]).json()["rows"]
        search = client.post("/api/search", json={"q": "brick mason"}).json()
    finally:
        app.dependency_overrides.clear()
    assert rows[0]["status"] == "degraded" and rows[0]["embed_source"] == "keyword"
    assert rows[0]["families"] == search["results"][:3]
    assert rows[0]["families"][0]["family_code"] == "9001"
    assert rows[1]["status"] in ("ok", "low") and rows[1]["embed_source"] == "cache"
    assert rows[2]["status"] == "degraded" and rows[2]["families"] == []
    assert "brick mason" not in caplog.text and "secret body" not in caplog.text
    assert api.calls == 2 * (1 + settings.query_retries)  # one batch call, then one search call


def test_rate_limit_cost():
    assert search_cost([], 500) == 0
    assert search_cost(["", "  "], 500) == 0
    assert search_cost(["a"], 500) == 1
    assert search_cost(["a"] * 10 + [""] * 5, 500) == 1
    assert search_cost(["a"] * 11, 500) == 2
    assert search_cost(["a"] * 200, 500) == 20


@pytest.fixture
def limited_client(stub_embedder):
    settings = dataclasses.replace(get_settings(), rate_per_minute=3, rate_per_day=600, trust_proxy=True)
    yield make_client(build_runtime(settings, api=stub_embedder))
    app.dependency_overrides.clear()


def test_batch_counts_against_the_search_limit(limited_client):
    one = {"X-Forwarded-For": "1.1.1.1"}
    assert batch(limited_client, ["brick mason"] * 11, one).status_code == 200  # costs 2 of 3
    assert limited_client.post("/api/search", json={"q": "brick mason"}, headers=one).status_code == 200
    blocked = batch(limited_client, ["brick mason"], one)
    assert blocked.status_code == 429
    assert blocked.json() == {"error": {"code": "rate_limited", "message": MSG_BUSY}}
    assert limited_client.post("/api/search", json={"q": "x y"}, headers=one).status_code == 429
    two = {"X-Forwarded-For": "2.2.2.2"}
    assert batch(limited_client, ["brick mason"] * 40, two).status_code == 429  # costs 4 of 3
