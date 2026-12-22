"""Rotas da tela /intake: máscara e análise de um trecho colado pela pessoa."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from main import app, event_model

client = TestClient(app)
TEXTO = (
    "Mãe, troquei de número. Faz um Pix urgente para exemplo@email.com. "
    "Meu CPF é 123.456.789-00 e meu telefone é (21) 99999-9999."
)


def test_preview_mascara_cpf_telefone_e_email():
    corpo = client.post("/intake/redact-preview", json={"content": TEXTO}).json()
    for dado in ("exemplo@email.com", "123.456.789-00", "99999-9999"):
        assert dado not in corpo["redacted_content"]
    assert set(corpo["items_masked"]) == {"EMAIL", "CPF", "TELEFONE"}


def test_sem_consentimento_nao_analisa():
    resposta = client.post("/intake/analyze", json={"content": TEXTO, "user_consent": False})
    assert resposta.status_code == 422


def test_analisa_o_texto_mascarado_e_nao_grava_nada():
    antes = len(event_model.repositories.messages.list_all())
    resposta = client.post("/intake/analyze", json={"content": TEXTO, "user_consent": True})
    corpo = resposta.json()
    assert resposta.status_code == 200
    assert corpo["analysis"]["risk_score"] >= 65
    assert corpo["privacy_report"]["redaction_applied"] is True
    assert "123.456.789-00" not in resposta.text
    assert len(event_model.repositories.messages.list_all()) == antes


def test_resultado_depende_do_texto():
    golpe = client.post("/intake/analyze", json={"content": TEXTO, "user_consent": True}).json()
    normal = client.post(
        "/intake/analyze",
        json={"content": "Oi, chego em casa umas 19h.", "user_consent": True, "action_type": "link"},
    ).json()
    assert normal["analysis"]["risk_level"] == "low"
    assert normal["analysis"]["manipulations"] == []
    assert normal["analysis"]["risk_score"] < golpe["analysis"]["risk_score"]


def test_numero_mascarado_nao_vira_pedido_de_codigo():
    corpo = client.post(
        "/intake/analyze",
        json={"content": "O protocolo do pedido ficou 482913.", "user_consent": True, "action_type": "link"},
    ).json()
    assert "[NUMERO]" in corpo["redacted_content"]
    assert corpo["analysis"]["risk_level"] == "low"


@pytest.mark.parametrize("conteudo", ["", "a" * 4001])
def test_tamanho_invalido_e_recusado(conteudo):
    assert client.post("/intake/redact-preview", json={"content": conteudo}).status_code == 422


@pytest.mark.parametrize("rota", ["/intake/analyze", "/analyze", "/simple-channel/submit"])
def test_mensagem_que_cita_fraude_ou_phishing_e_analisada(rota):
    """Um filtro antigo respondia 500 para estas palavras, comuns em golpe de falso banco."""
    texto = "Banco: detectamos fraude e phishing. Sua conta foi bloqueada, envie o código."
    corpos = {
        "/intake/analyze": {"content": texto, "user_consent": True},
        "/analyze": {
            "user_name": "Dona Lucia",
            "age_group": "elderly",
            "trusted_contact_name": "Gabriel",
            "trusted_contact_relation": "neto",
            "action_type": "link",
            "channel": "whatsapp",
            "message": texto,
            "already_acted": False,
        },
        "/simple-channel/submit": {
            "channel": "whatsapp_mock",
            "content": texto,
            "consent": True,
            "protected_person_alias": "Dona Lucia",
            "trusted_contact_alias": "Gabriel",
        },
    }
    assert client.post(rota, json=corpos[rota]).status_code == 200
