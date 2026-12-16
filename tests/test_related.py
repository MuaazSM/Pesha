"""GET /api/related/{family_code}: nearest families by stored `family`-view vectors; no embedding call."""
from __future__ import annotations

import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.settings import get_settings
from app.state import build_runtime, get_runtime
from tests.conftest import FIXTURES, StubEmbedder

CODE = "9001"
KEYS = {"family_code", "family_title", "division_title", "n_occupations", "score"}


@pytest.fixture
def stub(stub_embedder):
    return stub_embedder


@pytest.fixture
def client(stub):
    runtime = build_runtime(get_settings(), api=stub)
    app.dependency_overrides[get_runtime] = lambda: runtime
    yield TestClient(app)
    app.dependency_overrides.clear()


def _family_vectors() -> dict[str, np.ndarray]:
    vectors = np.load(FIXTURES / "index" / "vectors.f16.npy").astype(np.float32)
    out = {}
    for line in (FIXTURES / "index" / "vector_meta.jsonl").read_text(encoding="utf-8").splitlines():
        meta = json.loads(line)
        if meta["view"] == "family":
            out[meta["family"]] = vectors[meta["row"]]
    return out


def test_shape(client, stub):
    response = client.get(f"/api/related/{CODE}")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"family_code", "related"}
    assert body["family_code"] == CODE
    for item in body["related"]:
        assert set(item) == KEYS
        assert isinstance(item["n_occupations"], int)
        assert item["score"] == round(item["score"], 4)
    assert stub.calls == []


def test_self_excluded_and_five_results(client, stub):
    families = {f["code"] for f in map(json.loads, (FIXTURES / "data" / "processed" / "families.jsonl")
                                       .read_text(encoding="utf-8").splitlines())}
    assert len(families) == 6
    for code in sorted(families):
        related = client.get(f"/api/related/{code}").json()["related"]
        assert len(related) == 5
        assert code not in [r["family_code"] for r in related]
        assert {r["family_code"] for r in related} == families - {code}
    assert stub.calls == []


def test_order_by_cosine_then_code(client, stub):
    vectors = _family_vectors()
    related = client.get(f"/api/related/{CODE}").json()["related"]
    expected = sorted(((-float(vectors[CODE] @ v), code) for code, v in vectors.items() if code != CODE))
    assert [r["family_code"] for r in related] == [code for _, code in expected[:5]]
    assert [r["score"] for r in related] == [round(-s, 4) for s, _ in expected[:5]]
    pairs = [(-r["score"], r["family_code"]) for r in related]
    assert pairs == sorted(pairs)
    assert stub.calls == []


def test_unknown_family_is_404_in_error_shape(client, stub):
    response = client.get("/api/related/0000")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
    assert stub.calls == []


def test_no_embedding_call(client, stub):
    client.get(f"/api/related/{CODE}")
    client.get("/api/related/0000")
    assert stub.calls == []
