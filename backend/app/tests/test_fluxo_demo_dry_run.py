"""Fluxo principal em modo demo (DRY_RUN) sem Evolution API configurada.

Mensagem recebida -> sinais de golpe -> caso registrado -> alerta SIMULADO ao
contato de confiança. Nada sai do processo e nada vai para o remetente.
"""
from __future__ import annotations

from typing import Any, Mapping

import pytest
from app.channel_adapters import ChannelProvider, DeliveryStatus, OutboundMessage, OutboundMessageKind
from app.channel_adapters.evolution_demo_adapter import (
    EvolutionDemoAdapter,
    EvolutionDemoConfig,
)
from app.event_model import BotEventType, EventModelService
from app.evolution_demo import EvolutionDemoService

pytestmark = pytest.mark.usefixtures("consentimento_ativo")

SENDER = "5511999990001"
TRUSTED = "5511888882222"


class SpyTransport:
    """Registra qualquer tentativa de envio de rede. Nos testes daqui, nenhuma."""

    def __init__(self) -> None:
        self.calls: list[dict[str, str]] = []

    def send_text(self, *, api_url, api_key, instance_name, to_address, body) -> Mapping[str, Any]:
        self.calls.append({"to_address": to_address, "body": body})
        return {"messageId": "nao-deveria-acontecer"}


def _demo_config(**overrides: Any) -> EvolutionDemoConfig:
    # Postura padrão da demo local: DRY_RUN ligado, envio real desligado e
    # nenhuma instância Evolution configurada (sem URL, chave ou instância).
    values: dict[str, Any] = {
        "guardian_address": TRUSTED,
        "dry_run": True,
        "real_send_enabled": False,
    }
    values.update(overrides)
    return EvolutionDemoConfig(**values)


def _outbound(to_address: str = TRUSTED) -> OutboundMessage:
    return OutboundMessage(
        provider=ChannelProvider.EVOLUTION_DEMO,
        to=to_address,
        body="alerta de teste",
        templateName="guardian_alert",
        metadata={"kind": OutboundMessageKind.GUARDIAN_ALERT.value},
    )


def _upsert(message_id: str, text: str) -> dict[str, Any]:
    return {
        "event": "MESSAGES_UPSERT",
        "instance": "guardian-demo",
        "data": {
            "key": {"id": message_id, "remoteJid": f"{SENDER}@s.whatsapp.net", "fromMe": False},
            "pushName": "Desconhecido",
            "messageTimestamp": 1780000000,
            "message": {"conversation": text},
        },
    }


def _service(transport: SpyTransport) -> tuple[EvolutionDemoService, EventModelService]:
    event_model = EventModelService.in_memory()
    service = EvolutionDemoService(
        adapter=EvolutionDemoAdapter(config=_demo_config(), transport=transport),
        event_model=event_model,
    )
    return service, event_model


def test_dry_run_sem_evolution_configurada_simula_alerta_em_vez_de_falhar():
    transport = SpyTransport()
    adapter = EvolutionDemoAdapter(config=_demo_config(), transport=transport)

    result = adapter.sendMessage(_outbound())

    assert transport.calls == []
    assert result.simulated is True
    assert result.status == DeliveryStatus.SENT
    assert result.retryable is False
    assert result.raw["reason"] == "send_suppressed_dry_run"


def test_envio_real_liberado_sem_evolution_configurada_continua_falhando_sem_rede():
    # Gate aberto (dry_run desligado, envio real ligado, destinatário na
    # allowlist), mas sem instância Evolution: falha explícita, sem rede.
    transport = SpyTransport()
    config = _demo_config(
        dry_run=False,
        real_send_enabled=True,
        require_allowed_recipient=True,
        allowed_recipients=(TRUSTED,),
    )
    adapter = EvolutionDemoAdapter(config=config, transport=transport)

    result = adapter.sendMessage(_outbound())

    assert transport.calls == []
    assert result.status == DeliveryStatus.FAILED
    assert result.raw["reason"] == "evolution_demo_not_configured"


def test_golpe_em_dry_run_registra_caso_e_simula_alerta_so_ao_contato_de_confianca():
    transport = SpyTransport()
    service, event_model = _service(transport)

    response = service.handle_webhook(
        _upsert(
            "DEMO-GOLPE-1",
            "Mae, troquei de numero. Preciso de um Pix urgente agora. Nao liga, "
            "me manda o codigo que chegou por SMS.",
        )
    )

    assert response.accepted is True
    assert response.risk_level == "high"
    assert response.case_created is True
    assert response.case_id is not None
    assert event_model.repositories.cases.get(response.case_id) is not None

    # Alerta simulado, considerado entregue ao contato de confiança.
    assert response.guardian_notified is True
    alerts = [m for m in response.outbound_messages if m.kind == OutboundMessageKind.GUARDIAN_ALERT.value]
    assert len(alerts) == 1
    assert alerts[0].simulated is True
    assert alerts[0].status == DeliveryStatus.SENT.value
    assert alerts[0].to_address_masked.endswith(TRUSTED[-4:])

    # Regra cardinal: nenhuma mensagem para o remetente, e nada saiu para a rede.
    assert transport.calls == []
    assert all(not m.to_address_masked.endswith(SENDER[-4:]) for m in response.outbound_messages)
    assert BotEventType.RESPONSIBLE_NOTIFIED.value in response.events


def test_conversa_normal_em_dry_run_nao_vira_caso_nem_alerta():
    transport = SpyTransport()
    service, _ = _service(transport)

    response = service.handle_webhook(_upsert("DEMO-NORMAL-1", "Oi, chego em casa umas 19h. Beijo!"))

    assert response.case_created is False
    assert response.guardian_notified is False
    assert response.outbound_messages == []
    assert transport.calls == []
