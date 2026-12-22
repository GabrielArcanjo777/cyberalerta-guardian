"""Demanda 003: os exemplos da home e da demo saem do mesmo arquivo que este teste lê.

Se a home mudar um texto, ou uma regra mudar, e os dois deixarem de bater, quebra aqui.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.channel_adapters.evolution_demo_adapter import EvolutionDemoAdapter, EvolutionDemoConfig
from app.event_model import EventModelService
from app.event_model.risk_assessment_service import matched_rules_for
from app.evolution_demo import EvolutionDemoService
from main import app

pytestmark = pytest.mark.usefixtures("consentimento_ativo")

CENARIOS = json.loads(
    (Path(__file__).resolve().parents[3] / "frontend" / "lib" / "heroScenarios.json").read_text(encoding="utf-8")
)


def _sinais(texto: str) -> set[str]:
    return {rule.signal for rule in matched_rules_for(texto)}


@pytest.mark.parametrize("cenario", CENARIOS, ids=lambda c: c["id"])
def test_webhook_faz_o_que_a_home_diz(cenario):
    service = EvolutionDemoService(
        adapter=EvolutionDemoAdapter(
            config=EvolutionDemoConfig(guardian_address="5511888882222", dry_run=True)
        ),
        event_model=EventModelService.in_memory(),
    )
    resposta = service.handle_webhook(
        {
            "event": "MESSAGES_UPSERT",
            "instance": "demo",
            "data": {
                "key": {"id": cenario["id"], "remoteJid": "5511999990001@s.whatsapp.net", "fromMe": False},
                "messageTimestamp": 1780000000,
                "message": {"conversation": cenario["message"]},
            },
        }
    )
    assert resposta.risk_level == cenario["risk"]
    assert resposta.risk_score == cenario["score"]
    assert resposta.case_created is True
    assert resposta.guardian_notified is cenario["alerted"]


@pytest.mark.parametrize("cenario", CENARIOS, ids=lambda c: c["id"])
def test_demo_mostra_os_sinais_e_pesos_reais(cenario):
    regras = matched_rules_for(cenario["message"])
    assert cenario["signals"] == [{"id": regra.signal, "weight": regra.weight} for regra in regras]


@pytest.mark.parametrize("cenario", CENARIOS, ids=lambda c: c["id"])
def test_analyze_da_o_mesmo_score_do_webhook(cenario):
    resposta = TestClient(app).post(
        "/analyze",
        json={
            "user_name": "Dona Lucia",
            "age_group": "elderly",
            "trusted_contact_name": "Gabriel",
            "trusted_contact_relation": "neto",
            "action_type": "link",
            "channel": "whatsapp",
            "message": cenario["message"],
            "already_acted": False,
        },
    ).json()
    assert resposta["risk_score"] == cenario["score"]


@pytest.mark.parametrize(
    "texto",
    [
        "Meu cartão foi bloqueado, vou passar na agência amanhã.",
        "Fui no banco hoje resolver aquilo do cartão, tudo certo agora.",
        "Seu cartão novo chegou aqui em casa, passa pra buscar.",
        "Sua conta deu 42 reais, já paguei.",
    ],
)
def test_conversa_comum_sobre_cartao_nao_vira_falso_banco(texto):
    assert "fake_bank" not in _sinais(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "O filme ganhou o prêmio de melhor roteiro.",
        "A Ana ganhou uma bicicleta de aniversário.",
        "Saiu o resultado do sorteio do amigo oculto?",
    ],
)
def test_conversa_comum_sobre_premio_nao_vira_isca(texto):
    assert "prize_lure" not in _sinais(texto)
