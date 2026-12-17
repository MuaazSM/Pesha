"""eshram_best: the family's e-Shram-listed occupation closest to the query (fixtures, stub embedder, no network).

The batch CSV columns (web/app/batch/csv.ts) have no Python mirror, so only the API side is tested here.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.embed.api import ApiError
from app.main import app
from app.search.dense import occupation_dense
from app.settings import get_settings
from app.state import build_runtime, get_runtime

KEYS = {"code", "title", "job_role", "sector", "dense"}


def make_client(runtime) -> TestClient:
    app.dependency_overrides[get_runtime] = lambda: runtime
    return TestClient(app)


@pytest.fixture
def runtime(stub_embedder):
    return build_runtime(get_settings(), api=stub_embedder)


@pytest.fixture
def client(runtime):
    yield make_client(runtime)
    app.dependency_overrides.clear()


def card(body: dict, family_code: str) -> dict:
    return next(c for c in body["results"] if c["family_code"] == family_code)


def test_listed_occupation_that_is_not_the_top_one(client):
    body = client.post("/api/search", json={"q": "occ:9003.0100"}).json()
    top = body["results"][0]
    assert top["family_code"] == "9003"
    assert top["occupations"][0]["code"] == "9003.0100"
    assert top["occupations"][0]["eshram"] is None
    best = top["eshram_best"]
    assert set(best) == KEYS
    assert best["code"] == "9003.0200"
    assert best["title"] == "Harvest Picker"
    assert best["job_role"] == "Fixture Harvest Worker"  # lowest S.No, as published
    assert best["sector"] == "Fixture Agriculture"
    assert isinstance(best["dense"], float)


def test_best_is_the_highest_dense_among_all_listed_occupations(runtime, stub_embedder):
    client = make_client(runtime)
    try:
        body = client.post("/api/search", json={"q": "occ:9001.0500"}).json()
    finally:
        app.dependency_overrides.clear()
    ix = runtime.index
    vector = stub_embedder.embed(["occ:9001.0500"], None)[0]
    occ = occupation_dense(ix.V, ix.row_occ, vector, len(ix.occupations))
    for c in body["results"]:
        f = ix.family_index[c["family_code"]]
        listed = [i for i in ix.family_occs[f] if ix.occupations[i]["code"] in ix.eshram]
        if not listed:
            assert c["eshram_best"] is None
            continue
        expected = min(listed, key=lambda i: (-float(occ[i]), ix.occupations[i]["code"]))
        assert c["eshram_best"]["code"] == ix.occupations[expected]["code"]
        assert c["eshram_best"]["dense"] == round(float(occ[expected]), 4)


def test_family_without_listed_occupation_is_null(client):
    body = client.post("/api/search", json={"q": "occ:9002.0100"}).json()
    top = body["results"][0]
    assert top["family_code"] == "9002"
    assert top["eshram_best"] is None
    assert card(body, "9003")["eshram_best"]["code"] == "9003.0200"  # other families in the same answer still get one


def test_eshram_best_does_not_change_ranking(stub_embedder):
    with_list = build_runtime(get_settings(), api=stub_embedder)
    without = build_runtime(get_settings(), api=stub_embedder)
    without.index.eshram = {}
    a = with_list.service.search("occ:9003.0100")
    b = without.service.search("occ:9003.0100")
    assert all(c["eshram_best"] is None for c in b["results"])
    strip = [{k: v for k, v in c.items() if k != "eshram_best"} for c in a["results"]]
    assert [{k: v for k, v in c.items() if k not in ("eshram_best", "occupations")} for c in b["results"]] == \
        [{k: v for k, v in c.items() if k != "occupations"} for c in strip]
    assert [[o["code"] for o in c["occupations"]] for c in a["results"]] == \
        [[o["code"] for o in c["occupations"]] for c in b["results"]]


class FailingApi:
    source = "api"

    def embed(self, texts, instruction):
        raise ApiError("boom", status=503, body="")


def test_degraded_uses_lowest_listed_code_and_null_dense():
    client = make_client(build_runtime(get_settings(), api=FailingApi()))
    try:
        body = client.post("/api/search", json={"q": "stone setter"}).json()
    finally:
        app.dependency_overrides.clear()
    assert body["state"] == "degraded"
    top = body["results"][0]
    assert top["family_code"] == "9001"
    assert top["occupations"][0]["code"] == "9001.0200"
    assert top["eshram_best"] == {"code": "9001.0100", "title": "Brick Mason", "job_role": "Fixture Mason - General",
                                  "sector": "Fixture Construction", "dense": None}


def test_compare_keyword_results_carry_it_too(client):
    body = client.post("/api/search", json={"q": "harvest picker", "compare": True}).json()
    for c in body["keyword_results"]:
        assert "eshram_best" in c
        if c["eshram_best"] is not None:
            assert c["eshram_best"]["dense"] is None


def test_batch_row_carries_top_family_eshram_best(client):
    body = client.post("/api/batch", json={"lines": ["occ:9003.0100", "occ:9002.0100", ""]}).json()
    rows = body["rows"]
    assert rows[0]["eshram_best"] == rows[0]["families"][0]["eshram_best"]
    assert rows[0]["eshram_best"]["code"] == "9003.0200"
    assert rows[1]["families"][0]["family_code"] == "9002" and rows[1]["eshram_best"] is None
    assert rows[2]["status"] == "skipped" and rows[2]["eshram_best"] is None
    search = client.post("/api/search", json={"q": "occ:9003.0100"}).json()
    assert rows[0]["families"] == search["results"][:3]


def test_vectors_are_scored_without_a_model_call(client, stub_embedder):
    client.post("/api/search", json={"q": "occ:9003.0100"})
    assert len(stub_embedder.calls) == 1  # the query only; eshram_best adds no call
