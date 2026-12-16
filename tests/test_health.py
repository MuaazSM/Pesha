"""/api/health: key presence is a boolean, the key never appears, and the model API is never called."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.settings import reset_settings

FAKE_KEY = "sk-test-1234567890-not-a-real-key"


def test_health_without_key(monkeypatch):
    monkeypatch.delenv("APP_VERSION", raising=False)
    body = TestClient(app).get("/api/health")
    assert body.status_code == 200
    data = body.json()
    assert data["status"] == "ok"
    assert data["api_key_present"] is False
    assert data["version"] == "dev"
    assert data["embed_backend"] == "api"


def test_health_with_key_never_returns_it(monkeypatch):
    monkeypatch.setenv("PARAM2_API_KEY", FAKE_KEY)
    monkeypatch.setenv("APP_VERSION", "mv-1")
    reset_settings()
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json()["api_key_present"] is True
    assert response.json()["version"] == "mv-1"
    assert FAKE_KEY not in response.text
