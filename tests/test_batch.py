"""POST /api/batch against the fixture index with the stub embedder (no network, no key)."""
from __future__ import annotations

import dataclasses

import pytest
from fastapi.testclient import TestClient

from app.embed.api import ApiError
from app.main import app
from app.models import MSG_BUSY
from app.routes.batch import batch_cost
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
    assert set(rows[0]) == {"line", "text", "status", "embed_source", "families", "eshram_codes"}
    assert rows[0]["status"] == "ok" and rows[0]["embed_source"] == "api"
    assert rows[0]["families"][0]["family_code"] == "9003"
    assert rows[0]["families"][0]["occupations"][0]["code"] == "9003.0200"
    assert len(rows[0]["families"]) == 3
    assert set(rows[0]["families"][0]) == {"rank", "family_code", "family_title", "division_code", "division_title",
                                           "score", "dense_rank", "bm25_rank", "occupations", "n_occupations",
                                           "is_catchall", "evidence", "eshram_codes"}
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


def test_rate_limit_cost_is_api_embeddings(stub_embedder):
    runtime = build_runtime(get_settings(), api=stub_embedder)
    assert batch_cost([], runtime) == 1
    assert batch_cost(["", "  "], runtime) == 1
    assert batch_cost([CACHED, "  Cached   FIXTURE query "], runtime) == 1
    assert batch_cost(["brick mason"] * 5, runtime) == 1
    assert batch_cost(["brick mason", " brick   mason ", CACHED, "x"], runtime) == 1
    assert batch_cost(["a1 one", "b2 two", "c3 three", CACHED, ""], runtime) == 3
    assert batch_cost([f"worker {i:03d}" for i in range(200)], runtime) == 200
    assert stub_embedder.calls == []  # working out the cost embeds nothing


def test_cost_equals_texts_sent_to_the_api(client, stub_embedder):
    lines = ["occ:9003.0200", CACHED, "brick mason", "", "stone   setter", "brick mason", "x"]
    runtime = build_runtime(get_settings(), api=stub_embedder)
    cost = batch_cost(lines, runtime)
    assert batch(client, lines).status_code == 200
    assert sum(len(texts) for texts, _ in stub_embedder.calls) == cost == 3


@pytest.fixture
def limited_client(stub_embedder):
    settings = dataclasses.replace(get_settings(), rate_per_minute=3, rate_per_day=10, trust_proxy=True)
    yield make_client(build_runtime(settings, api=stub_embedder))
    app.dependency_overrides.clear()


def misses(n, tag):
    return [f"{tag} worker {i:03d}" for i in range(n)]


def test_batch_counts_against_the_search_limit(limited_client, stub_embedder):
    one = {"X-Forwarded-For": "1.1.1.1"}
    assert batch(limited_client, ["brick mason"] * 11, one).status_code == 200  # one distinct miss: costs 1
    assert limited_client.post("/api/search", json={"q": "brick mason"}, headers=one).status_code == 200
    assert limited_client.post("/api/search", json={"q": "brick mason"}, headers=one).status_code == 200
    assert limited_client.post("/api/search", json={"q": "x y"}, headers=one).status_code == 429  # 3 a minute
    assert batch(limited_client, [CACHED], one).status_code == 200  # costs 1 (day: 4 of 10)
    calls = len(stub_embedder.calls)
    blocked = batch(limited_client, misses(7, "a"), one)  # 4 + 7 > 10 a day
    assert blocked.status_code == 429
    assert blocked.json() == {"error": {"code": "rate_limited", "message": MSG_BUSY}}
    assert len(stub_embedder.calls) == calls  # nothing embedded
    assert batch(limited_client, misses(6, "b"), one).status_code == 200  # nothing was charged: 4 + 6 = 10
    assert batch(limited_client, [""], one).status_code == 429  # even an empty batch costs 1
    two = {"X-Forwarded-For": "2.2.2.2"}
    assert batch(limited_client, misses(11, "c"), two).status_code == 429  # 11 > 10 a day
    for _ in range(3):  # the refused batch recorded nothing for this address
        assert limited_client.post("/api/search", json={"q": "brick mason"}, headers=two).status_code == 200


def test_batch_minute_window_is_at_least_200(stub_embedder):
    settings = dataclasses.replace(get_settings(), rate_per_minute=3, rate_per_day=600, trust_proxy=True)
    client = make_client(build_runtime(settings, api=stub_embedder))
    one = {"X-Forwarded-For": "1.1.1.1"}
    try:
        assert batch(client, misses(200, "d"), one).status_code == 200
        assert batch(client, misses(1, "e"), one).status_code == 429  # 201 in the minute
        assert client.post("/api/search", json={"q": "brick mason"}, headers=one).status_code == 429
    finally:
        app.dependency_overrides.clear()


def test_line_over_max_chars_is_too_long(client, stub_embedder):
    secret = "secretword "
    long_line = (secret * 50)[:501]
    response = batch(client, ["brick mason", long_line, "stone setter", long_line])
    assert response.status_code == 400
    error = response.json()["error"]
    assert set(error) == {"code", "message"}
    assert error["code"] == "too_long"
    assert "2, 4" in error["message"] and "secretword" not in error["message"]
    assert stub_embedder.calls == []
    assert batch(client, ["brick mason", "b" * 500]).status_code == 200


def test_length_is_measured_on_the_raw_line_like_search(client):
    padded = "brick mason" + " " * 490  # 501 raw, 11 after normalising
    assert client.post("/api/search", json={"q": padded}).status_code == 400
    assert batch(client, [padded]).json()["error"]["code"] == "too_long"
    devanagari = "\u0930" * 500  # 500 code points
    assert client.post("/api/search", json={"q": devanagari}).status_code == 200
    assert batch(client, [devanagari]).status_code == 200


def test_raw_caps_before_any_processing(client, stub_embedder):
    huge = "brick " * 400  # 2400 characters
    response = batch(client, ["ok line", huge])
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "too_long"
    assert "2000" in response.json()["error"]["message"] and "brick" not in response.json()["error"]["message"]
    assert batch(client, [huge] * 201).json()["error"]["code"] == "too_many"
    assert stub_embedder.calls == []


def test_rejected_lengths_cost_nothing(limited_client):
    one = {"X-Forwarded-For": "1.1.1.1"}
    for _ in range(5):
        assert batch(limited_client, ["a" * 501], one).status_code == 400
        assert batch(limited_client, ["brick mason"] * 201, one).status_code == 400
    for _ in range(3):
        assert limited_client.post("/api/search", json={"q": "brick mason"}, headers=one).status_code == 200
