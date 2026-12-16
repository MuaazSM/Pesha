"""ApiEmbedder against httpx.MockTransport: request shape, headers, ordering, retries, norm check. No network."""
from __future__ import annotations

import dataclasses
import json

import httpx
import numpy as np
import pytest

from app.embed.api import ApiEmbedder, ApiError, embeddings_url
from app.settings import get_settings

DIMS = 8
KEY = "sekret-key-123"


def make_settings(**overrides):
    base = dict(api_base="https://api.example.test", api_key=KEY, api_model="", api_auth_header="Authorization",
                dims=DIMS, batch=3, timeout_s=5)
    base.update(overrides)
    return dataclasses.replace(get_settings(), **base)


def unit(i: int) -> list[float]:
    v = np.zeros(DIMS)
    v[i % DIMS] = 1.0
    return v.tolist()


class Recorder:
    """A handler that records requests and answers with unit vectors (row i = basis vector of the input number)."""

    def __init__(self, shuffle: bool = False, statuses: list[int] | None = None, scale: float = 1.0):
        self.requests: list[httpx.Request] = []
        self.shuffle = shuffle
        self.statuses = list(statuses or [])
        self.scale = scale

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.statuses:
            status = self.statuses.pop(0)
            if status != 200:
                return httpx.Response(status, text="nope", headers={"x-ratelimit-remaining": "0"})
        texts = json.loads(request.content)["input"]
        data = [{"index": i, "embedding": [x * self.scale for x in unit(int(t))]} for i, t in enumerate(texts)]
        if self.shuffle:
            data.reverse()
        return httpx.Response(200, json={"data": data}, headers={"x-ratelimit-remaining": "9"})

    def bodies(self) -> list[dict]:
        return [json.loads(r.content) for r in self.requests]


def embedder(handler, sleeps=None, **overrides) -> ApiEmbedder:
    waits = sleeps if sleeps is not None else []
    return ApiEmbedder(make_settings(**overrides), sleep=waits.append, transport=httpx.MockTransport(handler))


def test_body_without_instruction_has_no_instruction_or_model():
    h = Recorder()
    embedder(h).embed(["0", "1"], None)
    assert h.bodies() == [{"input": ["0", "1"], "dimensions": DIMS}]


def test_body_with_instruction():
    h = Recorder()
    embedder(h).embed(["0"], "Retrieve text based on user query.")
    assert h.bodies()[0] == {"input": ["0"], "dimensions": DIMS, "instruction": "Retrieve text based on user query."}


def test_empty_instruction_string_is_still_sent():
    h = Recorder()
    embedder(h).embed(["0"], "")
    assert h.bodies()[0]["instruction"] == ""


def test_model_field_only_when_set():
    h = Recorder()
    embedder(h, api_model="param2-emb").embed(["0"], None)
    assert h.bodies()[0]["model"] == "param2-emb"
    h2 = Recorder()
    embedder(h2, api_model="").embed(["0"], None)
    assert "model" not in h2.bodies()[0]


def test_url_rules():
    assert embeddings_url("https://a.test") == "https://a.test/v1/embeddings"
    assert embeddings_url("https://a.test/") == "https://a.test/v1/embeddings"
    assert embeddings_url("https://a.test/custom/embeddings") == "https://a.test/custom/embeddings"
    h = Recorder()
    embedder(h).embed(["0"], None)
    assert str(h.requests[0].url) == "https://api.example.test/v1/embeddings"
    h2 = Recorder()
    embedder(h2, api_base="https://api.example.test/v2/embeddings").embed(["0"], None)
    assert str(h2.requests[0].url) == "https://api.example.test/v2/embeddings"


def test_authorization_header_is_bearer():
    h = Recorder()
    embedder(h).embed(["0"], None)
    assert h.requests[0].headers["authorization"] == f"Bearer {KEY}"


def test_custom_header_carries_the_bare_key():
    h = Recorder()
    embedder(h, api_auth_header="X-API-Key").embed(["0"], None)
    assert h.requests[0].headers["x-api-key"] == KEY
    assert "authorization" not in h.requests[0].headers


def test_rows_are_ordered_by_index():
    h = Recorder(shuffle=True)
    out = embedder(h, batch=8).embed(["0", "1", "2"], None)
    assert out.shape == (3, DIMS)
    assert [int(np.argmax(r)) for r in out] == [0, 1, 2]


def test_batches_by_setting_and_keeps_order():
    h = Recorder()
    out = embedder(h, batch=3).embed([str(i) for i in range(7)], None)
    assert [len(b["input"]) for b in h.bodies()] == [3, 3, 1]
    assert [int(np.argmax(r)) for r in out] == list(range(7))
    assert out.dtype == np.float32


def test_empty_input_makes_no_call():
    h = Recorder()
    out = embedder(h).embed([], None)
    assert out.shape == (0, DIMS)
    assert h.requests == []


def test_retries_429_and_5xx_with_backoff_then_succeeds():
    h = Recorder(statuses=[429, 503, 500, 200])
    waits: list[float] = []
    out = embedder(h, sleeps=waits).embed(["0"], None)
    assert out.shape == (1, DIMS)
    assert waits == [2, 4, 8]
    assert len(h.requests) == 4


def test_gives_up_after_2_4_8_16():
    h = Recorder(statuses=[503] * 10)
    waits: list[float] = []
    with pytest.raises(ApiError) as info:
        embedder(h, sleeps=waits).embed(["0"], None)
    assert waits == [2, 4, 8, 16]
    assert len(h.requests) == 5
    assert info.value.status == 503


def test_no_retry_on_other_4xx():
    h = Recorder(statuses=[401])
    waits: list[float] = []
    with pytest.raises(ApiError) as info:
        embedder(h, sleeps=waits).embed(["0"], None)
    assert waits == []
    assert len(h.requests) == 1
    assert info.value.status == 401
    assert info.value.body == "nope"


def test_rate_limit_headers_are_exposed():
    h = Recorder()
    e = embedder(h)
    e.embed(["0"], None)
    assert e.last_status == 200
    assert e.last_rate_headers == {"x-ratelimit-remaining": "9"}


def test_norm_outside_tolerance_raises():
    with pytest.raises(ApiError, match="norms"):
        embedder(Recorder(scale=1.05)).embed(["0"], None)
    with pytest.raises(ApiError, match="norms"):
        embedder(Recorder(scale=0.5)).embed(["0"], None)


def test_norm_within_tolerance_is_renormalised():
    out = embedder(Recorder(scale=1.005)).embed(["0", "1"], None)
    assert np.allclose(np.linalg.norm(out, axis=1), 1.0, atol=1e-6)


def test_wrong_dims_and_bad_shape_raise():
    def wrong_dims(request):
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [1.0, 0.0]}]})

    def bad_shape(request):
        return httpx.Response(200, json={"vectors": []})

    with pytest.raises(ApiError, match="shape"):
        embedder(wrong_dims).embed(["0"], None)
    with pytest.raises(ApiError, match="expected shape"):
        embedder(bad_shape).embed(["0"], None)


def test_missing_settings_raise_without_leaking_key():
    with pytest.raises(ApiError, match="PARAM2_API_BASE"):
        ApiEmbedder(make_settings(api_base=""))
    with pytest.raises(ApiError, match="PARAM2_API_KEY"):
        ApiEmbedder(make_settings(api_key=""))


def test_key_never_appears_in_errors():
    h = Recorder(statuses=[401])
    with pytest.raises(ApiError) as info:
        embedder(h).embed(["0"], None)
    assert KEY not in str(info.value) and KEY not in info.value.body

    def boom(request):
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(ApiError) as info2:
        embedder(boom).embed(["0"], None)
    assert KEY not in str(info2.value)
