from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import api
from app.core.config import config
from app.storage import storage
from main import app

ENDPOINT = "/settings"


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


CHAVES = ("trusted_contact", "protected_number", "dry_run", "beta_real_send_enabled")


@pytest.fixture(autouse=True)
def restore_state():
    antes = {chave: getattr(config, chave) for chave in CHAVES}
    sender = api.guardian.sender.config
    yield
    api.guardian.sender.config = sender
    for chave, valor in antes.items():
        setattr(config, chave, valor)
        storage.put(chave, str(valor).lower() if isinstance(valor, bool) else valor)


def test_get_returns_current_settings(client: TestClient):
    response = client.get(ENDPOINT)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"protected_number", "trusted_contact", "dry_run", "beta_real_send_enabled"}
    assert body["trusted_contact"] == config.trusted_contact
    assert body["protected_number"] == config.protected_number
    assert isinstance(body["dry_run"], bool)
    assert isinstance(body["beta_real_send_enabled"], bool)


def test_put_protected_number_updates_and_persists(client: TestClient):
    response = client.put(ENDPOINT, json={"protected_number": "+5511977776666"})
    assert response.status_code == 200
    assert response.json()["protected_number"] == "+5511977776666"
    assert config.protected_number == "+5511977776666"
    assert storage.get("protected_number") == "+5511977776666"


def test_put_rejects_malformed_protected_number(client: TestClient):
    response = client.put(ENDPOINT, json={"protected_number": "abc"})
    assert response.status_code == 422


def test_put_both_numbers_together(client: TestClient):
    response = client.put(ENDPOINT, json={
        "protected_number": "+5511977776666",
        "trusted_contact": "+5511999990001",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["protected_number"] == "+5511977776666"
    assert body["trusted_contact"] == "+5511999990001"


def test_put_only_trusted_leaves_protected_untouched(client: TestClient):
    client.put(ENDPOINT, json={"protected_number": "+5511977776666"})
    client.put(ENDPOINT, json={"trusted_contact": "+5511999990001"})
    assert config.protected_number == "+5511977776666"


def test_toggle_dry_run_updates_runtime_and_persists(client: TestClient):
    response = client.put(ENDPOINT, json={"dry_run": False})
    assert response.status_code == 200
    assert response.json()["dry_run"] is False
    assert config.dry_run is False
    assert api.guardian.sender.config.dry_run is False
    assert storage.get("dry_run") == "false"

    response = client.put(ENDPOINT, json={"dry_run": True})
    assert response.json()["dry_run"] is True
    assert api.guardian.sender.config.dry_run is True


def test_toggle_real_send_pins_allowlist_to_trusted_contact(client: TestClient):
    client.put(ENDPOINT, json={"trusted_contact": "+5511999990001"})
    # In development (AUTH_REQUIRE_SENSITIVE_ROUTES=false), enabling real
    # send via request is blocked. Real send must be enabled only through
    # trusted .env configuration, not via the runtime API.
    response = client.put(ENDPOINT, json={"dry_run": False, "beta_real_send_enabled": True})
    assert response.status_code == 403

    # The adapter must remain in its safe default after the blocked request.
    adapter_cfg = api.guardian.sender.config
    assert adapter_cfg.real_send_enabled is False

    # Invariante: a allowlist continua cravada no contato de confiança.
    assert adapter_cfg.allowed_recipients == ("+5511999990001",)


def test_toggle_rejects_non_boolean(client: TestClient):
    assert client.put(ENDPOINT, json={"dry_run": "sim"}).status_code == 422
    assert client.put(ENDPOINT, json={"beta_real_send_enabled": 1}).status_code == 422


def test_put_valid_number_updates_and_propagates(client: TestClient):
    response = client.put(ENDPOINT, json={"trusted_contact": "+5511999990001"})
    assert response.status_code == 200
    assert response.json()["trusted_contact"] == "+5511999990001"

    # Runtime config and both service singletons are updated in place.
    assert config.trusted_contact == "+5511999990001"
    assert api.guardian.sender.config.trusted_contact == "+5511999990001"


def test_put_persists_to_storage(client: TestClient):
    client.put(ENDPOINT, json={"trusted_contact": "+5521988887777"})
    # Value is written to the store so it survives a backend restart.
    assert storage.get("trusted_contact") == "+5521988887777"


def test_put_rejects_malformed_number(client: TestClient):
    response = client.put(ENDPOINT, json={"trusted_contact": "not-a-phone"})
    assert response.status_code == 422
    # State is left untouched when validation fails.
    assert config.trusted_contact != "not-a-phone"


def test_put_rejects_too_short_number(client: TestClient):
    response = client.put(ENDPOINT, json={"trusted_contact": "+55119"})
    assert response.status_code == 422


def test_put_empty_clears_contact(client: TestClient):
    client.put(ENDPOINT, json={"trusted_contact": "+5511999990001"})
    response = client.put(ENDPOINT, json={"trusted_contact": ""})
    assert response.status_code == 200
    assert response.json()["trusted_contact"] == ""
    assert config.trusted_contact == ""
    # With no contact, the demo service falls back to simulated alerts.
    assert api.guardian.sender.config.trusted_contact is None


def test_put_accepts_number_without_plus(client: TestClient):
    response = client.put(ENDPOINT, json={"trusted_contact": "5511999990001"})
    assert response.status_code == 200
    assert response.json()["trusted_contact"] == "5511999990001"


def test_put_missing_field_treated_as_empty(client: TestClient):
    response = client.put(ENDPOINT, json={})
    assert response.status_code == 200
    assert response.json()["trusted_contact"] == ""
