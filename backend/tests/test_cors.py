"""
CORS policy per configuration.

Production allows only the two thedreamerscave.club origins; development
adds the localhost dev origins. No configuration sends
Access-Control-Allow-Credentials: auth rides on same-origin cookies through
the Nuxt BFF / Apache, never on cross-origin credentialed requests.

Each test builds its own app with create_app(<config>) (init_pool replaced
by a no-op, production secrets set to strong random values) and sends a
real preflight through the Flask-CORS extension.
"""
from __future__ import annotations

import secrets

import pytest

from app import create_app
from app.config import DevelopmentConfig, ProductionConfig

PROD_ORIGINS = ("https://thedreamerscave.club", "https://www.thedreamerscave.club")
DEV_ORIGINS = ("http://localhost:3000", "http://localhost:5173", "http://localhost:9503")


@pytest.fixture
def build_client(monkeypatch):
    monkeypatch.setattr("app.init_pool", lambda app: None)
    for key in ("SECRET_KEY", "JWT_SECRET_KEY"):
        monkeypatch.setattr(ProductionConfig, key, secrets.token_urlsafe(48))

    def _build(config_class):
        return create_app(config_class).test_client()

    return _build


def _preflight(client, origin: str):
    return client.options(
        "/api/health",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
        },
    )


@pytest.mark.parametrize("origin", DEV_ORIGINS)
def test_production_refuses_localhost_origins(build_client, origin):
    resp = _preflight(build_client(ProductionConfig), origin)
    assert "Access-Control-Allow-Origin" not in resp.headers


@pytest.mark.parametrize("origin", PROD_ORIGINS)
def test_production_allows_site_origins_without_credentials(build_client, origin):
    resp = _preflight(build_client(ProductionConfig), origin)
    assert resp.headers.get("Access-Control-Allow-Origin") == origin
    assert "Access-Control-Allow-Credentials" not in resp.headers


@pytest.mark.parametrize("origin", (*DEV_ORIGINS, *PROD_ORIGINS))
def test_development_allows_localhost_and_site_origins(build_client, origin):
    resp = _preflight(build_client(DevelopmentConfig), origin)
    assert resp.headers.get("Access-Control-Allow-Origin") == origin
    assert "Access-Control-Allow-Credentials" not in resp.headers


def test_development_refuses_unlisted_origin(build_client):
    resp = _preflight(build_client(DevelopmentConfig), "https://evil.example")
    assert "Access-Control-Allow-Origin" not in resp.headers
