"""Fase 4 — rate-limit anti-spoofing and security headers."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.config import config
from app.core.security import _client_identifier
from main import app


class _FakeClient:
    def __init__(self, host: str | None):
        self.host = host


class _FakeRequest:
    def __init__(self, headers: dict, host: str | None):
        self.headers = headers
        self.client = _FakeClient(host)


def test_forwarded_for_ignored_from_untrusted_peer(monkeypatch):
    monkeypatch.setattr(config, "trusted_webhook_ips", [])
    request = _FakeRequest({"X-Forwarded-For": "1.2.3.4"}, "203.0.113.9")
    # Spoofed header must be ignored — the real peer IP is used instead.
    assert _client_identifier(request) == "203.0.113.9"


def test_forwarded_for_honored_from_trusted_proxy(monkeypatch):
    monkeypatch.setattr(config, "trusted_webhook_ips", ["203.0.113.9"])
    request = _FakeRequest({"X-Forwarded-For": "1.2.3.4"}, "203.0.113.9")
    assert _client_identifier(request) == "1.2.3.4"


def test_security_headers_are_present():
    client = TestClient(app)
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


def test_hsts_absent_when_cookies_not_secure(monkeypatch):
    monkeypatch.setattr(config, "auth_cookie_secure", False)
    client = TestClient(app)
    response = client.get("/health")
    assert "Strict-Transport-Security" not in response.headers


def test_evolution_webhook_without_secret_allowed_in_development(monkeypatch):
    monkeypatch.setattr(config, "evolution_webhook_secret", "")
    monkeypatch.setattr(config, "app_env", "development")
    client = TestClient(app)
    response = client.post("/webhook/evolution", json={})
    # Auth is bypassed in development; the request reaches payload handling.
    assert response.status_code not in (401, 403, 500)


def test_evolution_webhook_without_secret_rejected_in_production(monkeypatch):
    monkeypatch.setattr(config, "evolution_webhook_secret", "")
    monkeypatch.setattr(config, "app_env", "production")
    client = TestClient(app)
    response = client.post("/webhook/evolution", json={})
    assert response.status_code == 500


def test_evolution_webhook_rejects_wrong_secret(monkeypatch):
    monkeypatch.setattr(config, "evolution_webhook_secret", "top-secret")
    client = TestClient(app)
    response = client.post(
        "/webhook/evolution",
        json={},
        headers={"X-Evolution-Webhook-Secret": "wrong"},
    )
    assert response.status_code == 403


def test_evolution_webhook_accepts_correct_secret(monkeypatch):
    monkeypatch.setattr(config, "evolution_webhook_secret", "top-secret")
    client = TestClient(app)
    response = client.post(
        "/webhook/evolution",
        json={},
        headers={"X-Evolution-Webhook-Secret": "top-secret"},
    )
    assert response.status_code not in (401, 403, 500)


# -- production startup guards -------------------------------------------------


def test_production_refuses_empty_evolution_webhook_secret():
    """AppConfig must raise RuntimeError at import time when APP_ENV=production
    and EVOLUTION_WEBHOOK_SECRET is empty."""
    import os as _os

    _os.environ["APP_ENV"] = "production"
    _os.environ["EVOLUTION_WEBHOOK_SECRET"] = ""
    _os.environ["RATE_LIMIT_ENABLED"] = "true"  # satisfy the other prod guard
    try:
        from app.core.config import AppConfig

        AppConfig()
        pytest.fail("RuntimeError expected but not raised")
    except RuntimeError as exc:
        assert "EVOLUTION_WEBHOOK_SECRET" in str(exc)
    finally:
        _os.environ.pop("APP_ENV", None)
        _os.environ.pop("EVOLUTION_WEBHOOK_SECRET", None)
        _os.environ.pop("RATE_LIMIT_ENABLED", None)
        # The config module caches env reads — re-import is not enough.
        # For this test we construct a fresh AppConfig() which re-reads env.
        # The pop above restores the environment for subsequent tests.


def test_production_refuses_rate_limit_disabled():
    """AppConfig must raise RuntimeError when APP_ENV=production and
    RATE_LIMIT_ENABLED=false."""
    import os as _os

    _os.environ["APP_ENV"] = "production"
    _os.environ["RATE_LIMIT_ENABLED"] = "false"
    _os.environ["EVOLUTION_WEBHOOK_SECRET"] = "not-empty"
    try:
        from app.core.config import AppConfig

        AppConfig()
        pytest.fail("RuntimeError expected but not raised")
    except RuntimeError as exc:
        assert "RATE_LIMIT_ENABLED" in str(exc)
    finally:
        _os.environ.pop("APP_ENV", None)
        _os.environ.pop("RATE_LIMIT_ENABLED", None)
        _os.environ.pop("EVOLUTION_WEBHOOK_SECRET", None)
