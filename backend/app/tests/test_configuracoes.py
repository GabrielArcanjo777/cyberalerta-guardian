from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import api
from app.core.config import AppConfig, config
from app.storage import storage
from main import app

ENDPOINT = "/settings"


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


CHAVES = ("trusted_contact", "dry_run", "beta_real_send_enabled")
TRAVAS = ("auth_require_sensitive_routes", "evolution_webhook_secret", "real_send_locked")


@pytest.fixture(autouse=True)
def restore_state():
    antes = {chave: getattr(config, chave) for chave in (*CHAVES, *TRAVAS)}
    sender = api.guardian.sender.config
    yield
    api.guardian.sender.config = sender
    for chave, valor in antes.items():
        setattr(config, chave, valor)
        if chave in CHAVES:
            storage.put(chave, str(valor).lower() if isinstance(valor, bool) else valor)


def test_get_returns_current_settings(client: TestClient):
    response = client.get(ENDPOINT)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"trusted_contact", "dry_run", "beta_real_send_enabled"}
    assert body["trusted_contact"] == config.trusted_contact
    assert isinstance(body["dry_run"], bool)
    assert isinstance(body["beta_real_send_enabled"], bool)


def pronto_para_enviar(monkeypatch) -> None:
    """O .env de quem quer envio real. O login em si é testado em test_auth."""
    monkeypatch.setattr(config, "auth_require_sensitive_routes", True)
    monkeypatch.setattr(config, "evolution_webhook_secret", "segredo")
    app.dependency_overrides[api.require_sensitive_access] = lambda: None


@pytest.fixture(autouse=True)
def limpa_overrides():
    yield
    app.dependency_overrides.clear()


@pytest.mark.parametrize("pedido", [{"dry_run": False}, {"beta_real_send_enabled": True}])
def test_sem_login_obrigatorio_ninguem_mexe_nas_travas(client: TestClient, pedido):
    client.put(ENDPOINT, json={"trusted_contact": "+5511999990001"})
    assert client.put(ENDPOINT, json=pedido).status_code == 403
    assert api.guardian.sender.config.blocked_reason("+5511999990001") == "dry_run"


@pytest.mark.parametrize("falta", ["auth_require_sensitive_routes", "evolution_webhook_secret"])
def test_env_com_envio_ligado_nao_basta(client: TestClient, monkeypatch, falta):
    pronto_para_enviar(monkeypatch)
    config.dry_run, config.beta_real_send_enabled = False, True
    client.put(ENDPOINT, json={"trusted_contact": "+5511999990001"})
    assert api.guardian.sender.config.blocked_reason("+5511999990001") is None

    monkeypatch.setattr(config, falta, type(getattr(config, falta))())
    api.load_saved_settings()
    assert api.guardian.sender.config.blocked_reason("+5511999990001") == "dry_run"
    assert client.get(ENDPOINT).json()["dry_run"] is True


def test_envio_ligado_no_painel_sobrevive_a_reinicio_menos_se_o_env_proibir(client: TestClient, monkeypatch):
    pronto_para_enviar(monkeypatch)
    client.put(ENDPOINT, json={"trusted_contact": "+5511999990001"})
    assert client.put(ENDPOINT, json={"dry_run": False, "beta_real_send_enabled": True}).status_code == 200

    config.dry_run, config.beta_real_send_enabled = True, False  # o que um processo novo leria do .env
    api.load_saved_settings()
    enviar_para = api.guardian.sender.config.blocked_reason
    assert enviar_para("+5511999990001") is None
    assert enviar_para("+5511999990002") == "recipient_not_allowed"

    monkeypatch.setattr(config, "real_send_locked", True)  # DRY_RUN=true no .env
    api.load_saved_settings()
    assert api.guardian.sender.config.blocked_reason("+5511999990001") == "dry_run"
    assert client.put(ENDPOINT, json={"dry_run": False, "beta_real_send_enabled": True}).status_code == 403


@pytest.mark.parametrize(
    ("ambiente", "travado"),
    [({}, False), ({"DRY_RUN": "true"}, True), ({"BETA_REAL_SEND_ENABLED": "false"}, True), ({"DRY_RUN": "false"}, False)],
)
def test_env_so_trava_quando_diz_que_esta_desligado(monkeypatch, ambiente, travado):
    for nome in ("DRY_RUN", "BETA_REAL_SEND_ENABLED"):
        monkeypatch.delenv(nome, raising=False)
    for nome, valor in ambiente.items():
        monkeypatch.setenv(nome, valor)
    assert AppConfig().real_send_locked is travado


def test_contato_salvo_no_painel_vale_mais_que_o_do_env(client: TestClient):
    client.put(ENDPOINT, json={"trusted_contact": "+5521988880000"})
    config.trusted_contact = "+5521777770000"
    api.load_saved_settings()
    assert api.guardian.sender.config.trusted_contact == "+5521988880000"

    client.put(ENDPOINT, json={"trusted_contact": ""})
    config.trusted_contact = "+5521777770000"
    api.load_saved_settings()
    assert api.guardian.sender.config.trusted_contact is None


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


@pytest.mark.parametrize(
    ("digitado", "salvo"),
    [
        ("5511999990001", "+5511999990001"),
        ("51999990000", "+5551999990000"),
        ("(21) 99999-0000", "+5521999990000"),
        ("+351 912 345 678", "+351912345678"),
    ],
)
def test_numero_e_salvo_com_codigo_do_pais(client: TestClient, digitado, salvo):
    assert client.put(ENDPOINT, json={"trusted_contact": digitado}).json()["trusted_contact"] == salvo


def test_algarismo_de_outro_alfabeto_nao_e_numero(client: TestClient):
    assert client.put(ENDPOINT, json={"trusted_contact": "٥٥٢١٩٩٩٩٩٠٠٠٠"}).status_code == 422


def test_pedido_vazio_nao_muda_nada(client: TestClient):
    client.put(ENDPOINT, json={"trusted_contact": "+5511999990001"})
    assert client.put(ENDPOINT, json={}).json()["trusted_contact"] == "+5511999990001"
