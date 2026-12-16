"""FastAPI app. Task 4.3 adds the search routes and the static site; health never calls the model API."""
from __future__ import annotations

import os

from fastapi import FastAPI

from app.settings import get_settings

app = FastAPI(title="Pesha", docs_url=None, redoc_url=None)


@app.get("/api/health")
def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "version": os.environ.get("APP_VERSION", "").strip() or "dev",
        "embed_backend": settings.embed_backend,
        "api_key_present": bool(settings.api_key),
    }
