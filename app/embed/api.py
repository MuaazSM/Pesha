"""The Param 2 event API client: the only place the model is reached (PRD 9.1: C1, C2, C3).

Request shape is configurable (IMPLEMENTATION.md I11). Nothing here logs or prints the key, the
headers or the request body.
"""
from __future__ import annotations

import time
from typing import Callable, Sequence

import httpx
import numpy as np

from app.embed.base import normalize_rows
from app.settings import Settings

RETRY_WAITS_S = (2, 4, 8, 16)
NORM_TOLERANCE = 0.01
_BODY_PREVIEW_CHARS = 500


class ApiError(RuntimeError):
    """An API failure. Carries the response status and a short response body (never the request)."""

    def __init__(self, message: str, status: int | None = None, body: str = ""):
        super().__init__(message)
        self.status = status
        self.body = body


def embeddings_url(api_base: str) -> str:
    base = api_base.strip().rstrip("/")
    return base if base.endswith("/embeddings") else f"{base}/v1/embeddings"


def auth_headers(auth_header: str, key: str) -> dict[str, str]:
    name = auth_header.strip() or "Authorization"
    value = f"Bearer {key}" if name.lower() == "authorization" else key
    return {name: value, "Content-Type": "application/json"}


def request_body(texts: Sequence[str], instruction: str | None, dims: int, model: str) -> dict:
    body: dict = {"input": list(texts), "dimensions": dims}
    if instruction is not None:
        body["instruction"] = instruction
    if model:
        body["model"] = model
    return body


def _is_retryable(status: int) -> bool:
    return status == 429 or status >= 500


def _rate_headers(headers: httpx.Headers) -> dict[str, str]:
    return {k: v for k, v in headers.items() if "ratelimit" in k.lower().replace("-", "") or k.lower() == "retry-after"}


class ApiEmbedder:
    source = "api"

    def __init__(
        self,
        settings: Settings,
        *,
        sleep: Callable[[float], None] = time.sleep,
        transport: httpx.BaseTransport | None = None,
    ):
        if not settings.api_base:
            raise ApiError("PARAM2_API_BASE is not set")
        if not settings.api_key:
            raise ApiError("PARAM2_API_KEY is not set")
        self._url = embeddings_url(settings.api_base)
        self._headers = auth_headers(settings.api_auth_header, settings.api_key)
        self._model = settings.api_model
        self._dims = int(settings.dims)
        self._batch = max(1, int(settings.batch))
        self._timeout = float(settings.timeout_s)
        self._sleep = sleep
        self._transport = transport
        self.last_status: int | None = None
        self.last_rate_headers: dict[str, str] = {}

    def embed(self, texts: Sequence[str], instruction: str | None) -> np.ndarray:
        texts = list(texts)
        if not texts:
            return np.zeros((0, self._dims), dtype=np.float32)
        parts = [self._embed_batch(texts[i:i + self._batch], instruction) for i in range(0, len(texts), self._batch)]
        return np.vstack(parts)

    def _embed_batch(self, texts: list[str], instruction: str | None) -> np.ndarray:
        body = request_body(texts, instruction, self._dims, self._model)
        response = self._post_with_retries(body)
        return self._parse(response, len(texts))

    def _post_with_retries(self, body: dict) -> httpx.Response:
        with httpx.Client(timeout=self._timeout, transport=self._transport) as client:
            for attempt in range(len(RETRY_WAITS_S) + 1):
                response = self._post_once(client, body)
                self.last_status = response.status_code
                self.last_rate_headers = _rate_headers(response.headers)
                if response.status_code < 400:
                    return response
                if not _is_retryable(response.status_code) or attempt == len(RETRY_WAITS_S):
                    raise ApiError(
                        f"embedding API returned HTTP {response.status_code}",
                        status=response.status_code,
                        body=response.text[:_BODY_PREVIEW_CHARS],
                    )
                self._sleep(RETRY_WAITS_S[attempt])
        raise ApiError("embedding API retries exhausted")  # pragma: no cover

    def _post_once(self, client: httpx.Client, body: dict) -> httpx.Response:
        try:
            return client.post(self._url, json=body, headers=self._headers)
        except httpx.HTTPError as exc:
            # The exception text can name the URL but never the headers or body; keep only its type.
            raise ApiError(f"embedding API request failed: {type(exc).__name__}") from None

    def _parse(self, response: httpx.Response, expected: int) -> np.ndarray:
        try:
            rows = sorted(response.json()["data"], key=lambda item: item["index"])
            matrix = np.asarray([item["embedding"] for item in rows], dtype=np.float32)
        except (ValueError, KeyError, TypeError):
            raise ApiError("embedding API response is not the expected shape (data[i].embedding, index)",
                           status=response.status_code, body=response.text[:_BODY_PREVIEW_CHARS]) from None
        if matrix.ndim != 2 or matrix.shape != (expected, self._dims):
            raise ApiError(f"embedding API returned shape {tuple(matrix.shape)}, expected {(expected, self._dims)}",
                           status=response.status_code)
        norms = np.linalg.norm(matrix, axis=1)
        if np.any(np.abs(norms - 1.0) > NORM_TOLERANCE):
            raise ApiError(
                f"embedding norms outside 1 +/- {NORM_TOLERANCE} (min {norms.min():.4f}, max {norms.max():.4f}); "
                "the request shape is probably wrong",
                status=response.status_code,
            )
        return normalize_rows(matrix)
