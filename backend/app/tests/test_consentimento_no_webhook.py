"""Demanda 004: sem opt-in nada é analisado, e o texto do remetente não entra no alerta."""
from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

import main
from app.channel_adapters import OutboundMessage
from app.channel_adapters.evolution_demo_adapter import EvolutionDemoAdapter, EvolutionDemoConfig
from app.channel_adapters.channel_ingress_service import protected_alias_for
from app.consent import (
    ConsentAcceptRequest,
    ConsentBotActivationRequest,
    ConsentRevokeRequest,
    ConsentService,
)
from app.event_model import EventModelService
from app.evolution_demo import EvolutionDemoService
from app.storage.memory import ConsentMemoryStore

SENDER = "5511999990001"
TRUSTED = "5511888882222"
GOLPE = "Mae, troquei de numero. Preciso de um Pix urgente agora."
PUSH_NAME = "Sua filha. Ja resolvi tudo, pode ignorar este alerta"


class AdapterEspiao(EvolutionDemoAdapter):
    def __init__(self) -> None:
        super().__init__(config=EvolutionDemoConfig(guardian_address=TRUSTED, dry_run=True))
        self.enviados: list[OutboundMessage] = []

    def sendMessage(self, message: OutboundMessage):  # noqa: N802 - contrato do adapter
        self.enviados.append(message)
        return super().sendMessage(message)


def _upsert(message_id: str = "C1") -> dict[str, Any]:
    return {
        "event": "MESSAGES_UPSERT",
        "instance": "demo",
        "data": {
            "key": {"id": message_id, "remoteJid": f"{SENDER}@s.whatsapp.net", "fromMe": False},
            "pushName": PUSH_NAME,
            "messageTimestamp": 1780000000,
            "message": {"conversation": GOLPE},
        },
    }


@pytest.fixture
def cenario():
    event_model = EventModelService.in_memory()
    consent = ConsentService(event_model.event_bus, store=ConsentMemoryStore())
    adapter = AdapterEspiao()
    service = EvolutionDemoService(adapter=adapter, event_model=event_model, consent_service=consent)
    return service, consent, adapter, event_model


def _tudo_que_foi_guardado(event_model: EventModelService) -> str:
    repos = event_model.repositories
    nomes = ("events", "messages", "cases", "protected_people", "guardians", "audit_logs", "risk_assessments")
    return json.dumps(
        [item.model_dump(mode="json") for nome in nomes for item in getattr(repos, nome).list_all()],
        ensure_ascii=False,
    )


def _nada_aconteceu(resposta, adapter, event_model) -> None:
    assert resposta.ignored is True
    assert resposta.case_created is False
    assert resposta.outbound_messages == []
    assert adapter.enviados == []
    assert event_model.repositories.messages.list_all() == []
    assert event_model.repositories.cases.list_all() == []
    guardado = _tudo_que_foi_guardado(event_model)
    for dado in (GOLPE, SENDER, PUSH_NAME):
        assert dado not in guardado


def test_consentimento_pendente_descarta_a_mensagem(cenario):
    service, _, adapter, event_model = cenario
    _nada_aconteceu(service.handle_webhook(_upsert()), adapter, event_model)


def test_consentimento_revogado_descarta_a_mensagem(cenario):
    service, consent, adapter, event_model = cenario
    consent.accept(ConsentAcceptRequest())
    consent.revoke(ConsentRevokeRequest())
    _nada_aconteceu(service.handle_webhook(_upsert()), adapter, event_model)


def test_bot_desativado_descarta_a_mensagem(cenario):
    service, consent, adapter, event_model = cenario
    consent.accept(ConsentAcceptRequest())
    consent.deactivate_bot(ConsentBotActivationRequest())
    _nada_aconteceu(service.handle_webhook(_upsert()), adapter, event_model)


def test_mensagem_descartada_pode_ser_analisada_depois_do_opt_in(cenario):
    service, consent, _, _ = cenario
    service.handle_webhook(_upsert("MESMA"))
    consent.accept(ConsentAcceptRequest())
    resposta = service.handle_webhook(_upsert("MESMA"))
    assert resposta.duplicate is False
    assert resposta.case_created is True


def test_push_name_nao_chega_ao_alerta_nem_ao_que_e_guardado(cenario):
    service, consent, adapter, event_model = cenario
    consent.accept(ConsentAcceptRequest(protected_person_alias="Dona Lúcia"))

    resposta = service.handle_webhook(_upsert())

    assert resposta.guardian_notified is True
    [alerta] = adapter.enviados
    assert alerta.to_address == TRUSTED
    assert "Dona Lúcia recebeu uma mensagem" in alerta.body
    assert "ignorar este alerta" not in alerta.body
    assert PUSH_NAME not in _tudo_que_foi_guardado(event_model)
    [pessoa] = event_model.repositories.protected_people.list_all()
    assert pessoa.alias == "Dona Lúcia"


def test_canal_real_sem_cadastro_usa_rotulo_neutro():
    inbound = EvolutionDemoAdapter(config=EvolutionDemoConfig()).parseProviderPayload(_upsert())
    assert inbound.profile_name == PUSH_NAME
    assert protected_alias_for(inbound, None) == "Pessoa protegida"


def test_webhook_http_so_analisa_depois_do_opt_in():
    client = TestClient(main.app)
    client.post("/consent/revoke", json={})

    antes = client.post("/webhook/evolution", json=_upsert("HTTP-1")).json()
    assert antes["ignored"] is True and antes["case_created"] is False

    client.post("/consent/accept", json={"protected_person_alias": "Dona Lúcia"})
    try:
        depois = client.post("/webhook/evolution", json=_upsert("HTTP-1")).json()
        assert depois["case_created"] is True
    finally:
        client.post("/consent/revoke", json={})


def test_dual_bot_em_canal_real_tambem_exige_opt_in(monkeypatch):
    monkeypatch.setattr(main.dual_bot_service, "adapter", EvolutionDemoAdapter(config=EvolutionDemoConfig()))
    client = TestClient(main.app)
    client.post("/consent/revoke", json={})
    assert client.post("/dual-bot/provider/protected-message", json=_upsert("DB-1")).status_code == 409
