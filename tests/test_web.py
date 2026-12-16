"""The built site (web/out/) served by FastAPI: pages as HTML with the CSP header, and /api still answering JSON.

Skips when web/out/ has not been built (run `make web` first).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import CSP, WEB_OUT, app

pytestmark = pytest.mark.skipif(not (WEB_OUT / "index.html").is_file(), reason="web/out/ not built; run make web")

EXPECTED_CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; font-src 'self'; connect-src 'self'")


@pytest.fixture
def client():
    return TestClient(app)


@pytest.mark.parametrize("path", ["/", "/search/"])
def test_pages_are_served_as_html_with_csp(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers["content-security-policy"] == EXPECTED_CSP == CSP
    html = response.text
    assert 'translate="no"' in html
    assert '<meta name="google" content="notranslate"/>' in html


def test_search_page_turns_off_spellcheck(client):
    html = client.get("/search/").text.lower()
    assert 'spellcheck="false"' in html


def test_api_health_still_answers_json(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["status"] == "ok"
    assert response.headers["content-security-policy"] == EXPECTED_CSP


def test_static_assets_are_same_origin_and_carry_csp(client):
    response = client.get("/")
    assert "/_next/static/" in response.text
    asset = response.text.split('href="/_next/static/', 1)[1].split('"', 1)[0]
    asset_response = client.get(f"/_next/static/{asset}")
    assert asset_response.status_code == 200
    assert asset_response.headers["content-security-policy"] == EXPECTED_CSP
