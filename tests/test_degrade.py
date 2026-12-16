"""Survival modes: cache hit, keyword-only fallback, API failure, and the loading state."""
from __future__ import annotations

import dataclasses

import pytest
from fastapi.testclient import TestClient

from app.embed.api import ApiError
from app.embed.cache import QueryCache
from app.embed.chain import EmbedChain
from app.main import app
from app.search.service import SearchService
from app.settings import get_settings, reset_settings
from app.state import Index, build_runtime, get_runtime

CACHED = "cached fixture query"


@pytest.fixture
def no_backend(monkeypatch):
    monkeypatch.setenv("EMBED_BACKEND", "none")
    reset_settings()
    runtime = build_runtime(get_settings())
    app.dependency_overrides[get_runtime] = lambda: runtime
    yield TestClient(app)
    app.dependency_overrides.clear()


def post(client, q):
    return client.post("/api/search", json={"q": q}).json()


def test_cached_text_answers_in_full_without_a_backend(no_backend):
    body = post(no_backend, CACHED)
    assert body["embed_source"] == "cache"
    assert body["state"] in ("ok", "low")
    assert len(body["results"]) == 5
    assert all(card["score"]["dense"] is not None for card in body["results"])


def test_cache_matches_after_normalisation(no_backend):
    assert post(no_backend, "  Cached   FIXTURE query ")["embed_source"] == "cache"


def test_other_text_is_degraded_with_keyword_results(no_backend):
    body = post(no_backend, "brick mason")
    assert body["state"] == "degraded"
    assert body["notice"] == "MSG_DEGRADED"
    assert body["embed_source"] == "none"
    assert body["results"][0]["family_code"] == "9001"
    assert body["results"][0]["occupations"][0]["code"] == "9001.0100"
    assert body["results"][0]["occupations"][0]["dense"] is None


def test_degraded_with_no_keyword_match_has_no_cards(no_backend):
    body = post(no_backend, "zzzz qqqq")
    assert body["state"] == "degraded"
    assert body["results"] == []


class LoadingChain:
    loading = True

    def embed_query(self, text):
        return None, "none"


def test_loading_state_uses_keyword_results():
    settings = get_settings()
    service = SearchService(settings, Index(settings), LoadingChain())
    body = service.search("stone setter", compare=False)
    assert body["state"] == "loading"
    assert body["notice"] == "MSG_LOADING"
    assert body["results"][0]["family_code"] == "9001"


class FailingApi:
    source = "api"

    def __init__(self):
        self.calls = 0

    def embed(self, texts, instruction):
        self.calls += 1
        raise ApiError("boom", status=503, body="secret body")


def test_api_failure_falls_through_after_one_retry(caplog):
    settings = get_settings()
    api = FailingApi()
    chain = EmbedChain(settings, api=api, cache=QueryCache(settings))
    with caplog.at_level("WARNING"):
        assert chain.embed_query("brick mason") == (None, "none")
    assert api.calls == 1 + settings.query_retries
    assert "secret body" not in caplog.text
    assert chain.loading is False


def test_cache_hit_makes_no_api_call():
    settings = get_settings()
    api = FailingApi()
    vector, source = EmbedChain(settings, api=api, cache=QueryCache(settings)).embed_query(CACHED)
    assert source == "cache" and vector is not None and api.calls == 0


def test_api_success_is_labelled_api(stub_embedder):
    settings = get_settings()
    vector, source = EmbedChain(settings, api=stub_embedder).embed_query("occ:9003.0200")
    assert source == "api" and vector.shape == (settings.dims,)
    assert stub_embedder.calls[0][1] == settings.q_instr


def test_no_api_configured_means_cache_only():
    settings = dataclasses.replace(get_settings(), embed_backend="api", api_base="", api_key="")
    assert EmbedChain(settings).embed_query("brick mason") == (None, "none")
