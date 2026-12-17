"""eshram_codes: every e-Shram-listed occupation of a family, code ascending (fixtures, stub embedder, no network).

A lookup, not a ranking. The batch CSV columns (web/app/batch/csv.ts) have no Python mirror, so only the API side
is tested here.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.embed.api import ApiError
from app.main import app
from app.settings import get_settings
from app.state import build_runtime, get_runtime

KEYS = {"code", "title", "job_role", "sector"}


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


@pytest.fixture
def wide_runtime(stub_embedder):
    """The fixture list plus two more family-9003 codes, inserted out of code order (in memory only)."""
    rt = build_runtime(get_settings(), api=stub_embedder)
    rt.index.eshram = {"9003.0500": {"job_role": "Fixture Sower", "sector": "Fixture Agriculture"},
                       **rt.index.eshram,
                       "9003.0100": {"job_role": "Fixture Field Worker", "sector": "Fixture Agriculture"}}
    return rt


def card(body: dict, family_code: str) -> dict:
    return next(c for c in body["results"] if c["family_code"] == family_code)


def test_single_listed_occupation_as_published(client):
    body = client.post("/api/search", json={"q": "occ:9003.0100"}).json()
    top = body["results"][0]
    assert top["family_code"] == "9003"
    assert top["eshram_codes"] == [{"code": "9003.0200", "title": "Harvest Picker",
                                    "job_role": "Fixture Harvest Worker",  # lowest S.No, as published
                                    "sector": "Fixture Agriculture"}]


def test_lists_every_listed_occupation_in_code_order(wide_runtime):
    client = make_client(wide_runtime)
    try:
        body = client.post("/api/search", json={"q": "occ:9003.0100"}).json()
    finally:
        app.dependency_overrides.clear()
    top = card(body, "9003")
    codes = [e["code"] for e in top["eshram_codes"]]
    assert codes == ["9003.0100", "9003.0200", "9003.0500"]
    assert all(set(e) == KEYS for e in top["eshram_codes"])
    shown = {o["code"] for o in top["occupations"]}
    assert len(shown) == 3 and not set(codes) <= shown  # includes listed occupations outside the shown three


def test_matches_a_plain_lookup_for_every_card(wide_runtime):
    ix = wide_runtime.index
    body = wide_runtime.service.search("occ:9001.0500")
    for c in body["results"]:
        f = ix.family_index[c["family_code"]]
        expected = sorted(ix.occupations[i]["code"] for i in ix.family_occs[f] if ix.occupations[i]["code"] in ix.eshram)
        assert [e["code"] for e in c["eshram_codes"]] == expected


def test_family_without_listed_occupation_is_empty(client):
    body = client.post("/api/search", json={"q": "occ:9002.0100"}).json()
    top = body["results"][0]
    assert top["family_code"] == "9002"
    assert top["eshram_codes"] == []
    assert [e["code"] for e in card(body, "9003")["eshram_codes"]] == ["9003.0200"]


def test_eshram_codes_do_not_change_ranking(stub_embedder):
    with_list = build_runtime(get_settings(), api=stub_embedder)
    without = build_runtime(get_settings(), api=stub_embedder)
    without.index.eshram = {}
    a = with_list.service.search("occ:9003.0100")
    b = without.service.search("occ:9003.0100")
    assert all(c["eshram_codes"] == [] for c in b["results"])
    assert [{k: v for k, v in c.items() if k not in ("eshram_codes", "occupations")} for c in a["results"]] == \
        [{k: v for k, v in c.items() if k not in ("eshram_codes", "occupations")} for c in b["results"]]
    assert [[o["code"] for o in c["occupations"]] for c in a["results"]] == \
        [[o["code"] for o in c["occupations"]] for c in b["results"]]


class FailingApi:
    source = "api"

    def embed(self, texts, instruction):
        raise ApiError("boom", status=503, body="")


def test_degraded_path_lists_them_too():
    client = make_client(build_runtime(get_settings(), api=FailingApi()))
    try:
        body = client.post("/api/search", json={"q": "stone setter"}).json()
    finally:
        app.dependency_overrides.clear()
    assert body["state"] == "degraded"
    top = body["results"][0]
    assert top["family_code"] == "9001"
    assert top["eshram_codes"] == [{"code": "9001.0100", "title": "Brick Mason", "job_role": "Fixture Mason - General",
                                    "sector": "Fixture Construction"}]


def test_compare_keyword_results_carry_it_too(client):
    body = client.post("/api/search", json={"q": "harvest picker", "compare": True}).json()
    for c in body["keyword_results"]:
        assert isinstance(c["eshram_codes"], list)


def test_batch_row_carries_top_family_eshram_codes(client):
    body = client.post("/api/batch", json={"lines": ["occ:9003.0100", "occ:9002.0100", ""]}).json()
    rows = body["rows"]
    assert rows[0]["eshram_codes"] == rows[0]["families"][0]["eshram_codes"]
    assert [e["code"] for e in rows[0]["eshram_codes"]] == ["9003.0200"]
    assert rows[1]["families"][0]["family_code"] == "9002" and rows[1]["eshram_codes"] == []
    assert rows[2]["status"] == "skipped" and rows[2]["eshram_codes"] == []
    search = client.post("/api/search", json={"q": "occ:9003.0100"}).json()
    assert rows[0]["families"] == search["results"][:3]


def test_no_model_call_beyond_the_query(client, stub_embedder):
    client.post("/api/search", json={"q": "occ:9003.0100"})
    assert len(stub_embedder.calls) == 1  # the query only; eshram_codes is a lookup
