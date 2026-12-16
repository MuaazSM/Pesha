"""Embedder chain for live queries (PRD §7): cache, then the event API (C2), then nothing.

An API failure never reaches the user: it is logged by type and status only (no headers, no body)
and the request is answered without a vector.
"""
from __future__ import annotations

import dataclasses
import logging
from typing import Any, Sequence

import numpy as np

from app.embed.api import ApiEmbedder, ApiError
from app.embed.base import normalize_rows
from app.embed.cache import QueryCache
from app.settings import Settings

log = logging.getLogger("pesha.embed")


def _do_not_wait(_seconds: float) -> None:
    """The live path has one retry of its own (below); stop the client's slower retry ladder."""
    raise ApiError("not waiting for a retry on the live path")


class EmbedChain:
    def __init__(self, settings: Settings, api: Any = None, cache: QueryCache | None = None):
        self.settings = settings
        self.cache = cache if cache is not None else QueryCache(settings)
        self.api = self._api_for(settings, api)

    @staticmethod
    def _api_for(settings: Settings, api: Any) -> Any:
        if settings.embed_backend != "api":
            return None
        if api is not None:
            return api
        try:
            return ApiEmbedder(dataclasses.replace(settings, timeout_s=settings.query_timeout_s), sleep=_do_not_wait)
        except ApiError:
            log.warning("embedding API not configured; live queries use the cache only")
            return None

    @property
    def loading(self) -> bool:
        """Always False: there are no local weights to load."""
        return False

    def embed_query(self, text: str) -> tuple[np.ndarray | None, str]:
        vector = self.cache.get(text, self.settings.q_instr)
        if vector is not None:
            return vector, "cache"
        if self.api is not None:
            matrix = self._from_api([text])
            if matrix is not None:
                return matrix[0], "api"
        return None, "none"

    def embed_queries(self, texts: Sequence[str]) -> list[tuple[np.ndarray | None, str]]:
        """Many live queries at once (still C2): cache first, then every miss through the API in batches.

        Identical texts are embedded once. Batches hold `settings.batch` texts and get the same retry policy
        as one query. After a batch fails, the remaining misses are not sent: the API is treated as down for
        this request and those texts are answered without a vector, like a single failed query.
        """
        out: list[tuple[np.ndarray | None, str]] = [(None, "none")] * len(texts)
        misses: dict[str, list[int]] = {}
        for position, text in enumerate(texts):
            vector = self.cache.get(text, self.settings.q_instr)
            if vector is not None:
                out[position] = (vector, "cache")
            else:
                misses.setdefault(text, []).append(position)
        if self.api is None or not misses:
            return out
        unique = list(misses)
        size = max(1, int(self.settings.batch))
        for start in range(0, len(unique), size):
            chunk = unique[start:start + size]
            matrix = self._from_api(chunk)
            if matrix is None:
                break
            for row, text in enumerate(chunk):
                for position in misses[text]:
                    out[position] = (matrix[row].copy(), "api")
        return out

    def _from_api(self, texts: list[str]) -> np.ndarray | None:
        for attempt in range(1 + max(0, int(self.settings.query_retries))):
            try:
                matrix = normalize_rows(self.api.embed(texts, self.settings.q_instr))
                if matrix.shape[0] != len(texts):
                    raise ApiError(f"embedding API returned {matrix.shape[0]} rows for {len(texts)} texts")
                return matrix
            except ApiError as exc:
                log.warning("embedding API failed (attempt %d): status=%s", attempt + 1, exc.status)
            except Exception as exc:  # any client failure falls through to keyword results
                log.warning("embedding API failed (attempt %d): %s", attempt + 1, type(exc).__name__)
        return None
