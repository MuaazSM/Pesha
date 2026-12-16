"""The /api routes against the fixture index with the stub embedder (no network, no key)."""
from __future__ import annotations

import dataclasses
import json
import shutil

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.settings import get_settings, reset_settings
from app.state import build_runtime, get_runtime
from tests.conftest import FIXTURES, StubEmbedder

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
                                       "score", "dense_rank", "bm25_rank", "occupations", "n_occupations",
                                       "is_catchall", "evidence"}
    assert set(body["results"][0]["evidence"]) == {"view", "text"}
    assert set(body["results"][0]["occupations"][0]) == {"code", "title", "dense", "has_description", "is_catchall"}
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
    # Sinhala is not among the measured scripts; Tamil is, since S2 (17 Dec).
    assert post(client, "වැඩ කරන්නා").json()["banners"] == ["MSG_UNMEASURED"]
    assert post(client, "வேலை செய்பவர்").json()["banners"] == []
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


def catchall_client(tmp_path, monkeypatch, stub_embedder, mark_titles):
    """A client over a copy of the fixture where the given titles are replaced (occupation or family)."""
    root = tmp_path / "root"
    shutil.copytree(FIXTURES, root)
    processed = root / "data" / "processed"
    occupations = [json.loads(x) for x in (processed / "occupations.jsonl").read_text(encoding="utf-8").splitlines()]
    families = [json.loads(x) for x in (processed / "families.jsonl").read_text(encoding="utf-8").splitlines()]
    mark_titles(occupations, families)
    for name, rows in (("occupations", occupations), ("families", families)):
        (processed / f"{name}.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setenv("NCO_DATA_ROOT", str(root))
    reset_settings()
    return make_client(build_runtime(get_settings(), api=stub_embedder))


def family_card(client, code, occ="0100"):
    cards = {c["family_code"]: c for c in post(client, f"occ:{code}.{occ}").json()["results"]}
    return cards[code]


def test_catchall_flags_follow_the_title_rules(tmp_path, monkeypatch, stub_embedder):
    def mark(occupations, families):
        for occ in occupations:
            if occ["code"] == "9001.0200":
                occ["title"] = "Masons; Not Elsewhere Classified"
                occ["is_catchall"] = True
            if occ["family_code"] == "9002":  # every occupation catch-all
                occ["title"] = occ["title"] + ", Other"
                occ["is_catchall"] = True
        for fam in families:
            if fam["code"] == "9003":  # catch-all family title only
                fam["title"] = "Farm Workers, Other"

    client = catchall_client(tmp_path, monkeypatch, stub_embedder, mark)
    try:
        mixed = family_card(client, "9001", "0200")
        flags = {o["code"]: o["is_catchall"] for o in mixed["occupations"]}
        assert flags["9001.0200"] is True
        assert not any(v for code, v in flags.items() if code != "9001.0200")
        assert mixed["is_catchall"] is False
        assert family_card(client, "9002")["is_catchall"] is True
        assert family_card(client, "9003")["is_catchall"] is True
        assert family_card(client, "9004")["is_catchall"] is False
        body = post(client, "occ:9001.0200", compare=True).json()
        for card in body["results"] + body["keyword_results"]:
            assert isinstance(card["is_catchall"], bool)
            assert all(isinstance(o["is_catchall"], bool) for o in card["occupations"])
    finally:
        app.dependency_overrides.clear()
        reset_settings()


LONG_TITLE_TEXT = "Brick Mason. " + "A very long stored text that is cut at ninety characters and nothing more. " * 3


def test_evidence_is_the_first_90_characters_of_the_best_row(tmp_path, monkeypatch, stub_embedder):
    root = tmp_path / "root"
    shutil.copytree(FIXTURES, root)
    path = root / "index" / "texts.jsonl"
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    assert rows[0]["target"] == "9001.0100" and rows[0]["view"] == "title"
    rows[0]["text"] = LONG_TITLE_TEXT
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setenv("NCO_DATA_ROOT", str(root))
    reset_settings()
    client = make_client(build_runtime(get_settings(), api=stub_embedder))
    try:
        body = post(client, "occ:9001.0100").json()
        compared = post(client, "brick mason", compare=True).json()
    finally:
        app.dependency_overrides.clear()
    assert body["results"][0]["family_code"] == "9001"
    assert body["results"][0]["evidence"] == {"view": "title", "text": LONG_TITLE_TEXT[:90]}
    assert len(body["results"][0]["evidence"]["text"]) == 90
    # the keyword column is BM25 only, whatever the dense view says
    assert compared["keyword_results"][0]["evidence"] == {"view": "keyword", "text": "Brick Mason"}


def test_evidence_short_text_is_shown_whole(client):
    body = post(client, "occ:9003.0200").json()
    assert body["results"][0]["evidence"] == {"view": "title", "text": "Harvest Picker. Fixture Farm Labourers."}
    for card in body["results"]:
        assert card["evidence"]["view"] in {"title", "desc", "family", "hi"}
        assert 0 < len(card["evidence"]["text"]) <= 90


def test_evidence_is_keyword_when_there_is_no_vector(monkeypatch):
    monkeypatch.setenv("EMBED_BACKEND", "none")
    reset_settings()
    client = make_client(build_runtime(get_settings()))
    try:
        body = post(client, "brick mason").json()
    finally:
        app.dependency_overrides.clear()
    assert body["state"] == "degraded"
    assert body["results"][0]["family_code"] == "9001"
    assert body["results"][0]["evidence"] == {"view": "keyword", "text": "Brick Mason"}


class HindiRowEmbedder(StubEmbedder):
    """Answers every query with the vector of the fixture's Hindi family-name row."""

    def __init__(self):
        super().__init__()
        meta = [json.loads(x) for x in (FIXTURES / "index" / "vector_meta.jsonl").read_text(encoding="utf-8").splitlines()]
        self.row = next(m["row"] for m in meta if m["view"] == "hi")
        self.vector = np.load(FIXTURES / "index" / "vectors.f16.npy").astype(np.float32)[self.row]

    def embed(self, texts, instruction):
        return np.tile(self.vector, (len(texts), 1))


def test_family_hit_through_a_hindi_row_reports_hi():
    client = make_client(build_runtime(get_settings(), api=HindiRowEmbedder()))
    try:
        body = post(client, "anything at all").json()
    finally:
        app.dependency_overrides.clear()
    first = body["results"][0]
    assert first["family_code"] == "9001"
    assert first["evidence"] == {"view": "hi", "text": "राजमिस्त्री"}
