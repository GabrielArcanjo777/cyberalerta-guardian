# -*- coding: utf-8 -*-
"""Demonstra o fluxo principal ponta a ponta, em memória e sem rede.

    mensagem recebida -> sinais de golpe -> caso registrado -> alerta simulado
    ao contato de confiança (nunca ao remetente)

Usa o mesmo código de produção do webhook `/webhook/evolution`
(EvolutionDemoService + EvolutionDemoAdapter + EventModelService), mas:

  - não lê `.env`, não sobe servidor e não grava nada em disco;
  - força DRY_RUN=true e envio real desligado na configuração do adapter;
  - usa um transporte que ABORTA se alguém tentar enviar pela rede.

Uso (a partir de backend/):  python scripts/demo_fluxo.py
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.channel_adapters import OutboundMessage  # noqa: E402
from app.channel_adapters.evolution_demo_adapter import (  # noqa: E402
    EvolutionDemoAdapter,
    EvolutionDemoConfig,
)
from app.consent import ConsentAcceptRequest, ConsentService  # noqa: E402
from app.event_model import EventModelService  # noqa: E402
from app.evolution_demo import EvolutionDemoService  # noqa: E402
from app.storage.memory import ConsentMemoryStore  # noqa: E402

# Números fictícios (faixa de teste usada em toda a suíte).
REMETENTE = "5511999990001"
CONTATO_DE_CONFIANCA = "5511888882222"
PESSOA_PROTEGIDA = "Dona Lúcia"

MENSAGENS = [
    (
        "golpe",
        "Mae, troquei de numero. Preciso de um Pix urgente agora. Nao liga, "
        "me manda o codigo que chegou por SMS.",
    ),
    ("banco", "Banco XYZ: seu cartão foi bloqueado. Envie o código do SMS para desbloquear."),
    ("link", "Voce ganhou um premio! Resgate aqui: bit.ly/xz9-premio"),
    ("normal", "Oi, chego em casa umas 19h. Beijo!"),
]


class TransporteProibido:
    """Qualquer chamada aqui seria envio real. Na demo, isso é um erro."""

    def send_text(self, **_: Any) -> dict[str, Any]:
        raise RuntimeError("demo_fluxo: tentativa de envio pela rede bloqueada")


class AdapterQueMostraOAlerta(EvolutionDemoAdapter):
    """Guarda o texto do alerta para exibir; o envio segue pelo gate normal."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.alertas: list[OutboundMessage] = []

    def sendMessage(self, message: OutboundMessage):  # noqa: N802 - contrato do adapter
        self.alertas.append(message)
        return super().sendMessage(message)


def _payload(message_id: str, texto: str) -> dict[str, Any]:
    return {
        "event": "MESSAGES_UPSERT",
        "instance": "demo",
        "data": {
            "key": {"id": message_id, "remoteJid": f"{REMETENTE}@s.whatsapp.net", "fromMe": False},
            "pushName": "Desconhecido",
            "messageTimestamp": 1780000000,
            "message": {"conversation": texto},
        },
    }


def main() -> int:
    config = EvolutionDemoConfig(
        guardian_address=CONTATO_DE_CONFIANCA,
        dry_run=True,
        real_send_enabled=False,
    )
    assert config.real_send_blocked_reason(CONTATO_DE_CONFIANCA) == "dry_run"

    adapter = AdapterQueMostraOAlerta(config=config, transport=TransporteProibido())
    event_model = EventModelService.in_memory()
    consentimento = ConsentService(event_model.event_bus, store=ConsentMemoryStore())
    service = EvolutionDemoService(
        adapter=adapter, event_model=event_model, consent_service=consentimento
    )

    print("CyberAlerta Guardian — demo do fluxo principal (DRY_RUN, sem rede)\n")
    sem_opt_in = service.handle_webhook(_payload("DEMO-0", MENSAGENS[0][1]))
    assert sem_opt_in.ignored and not sem_opt_in.case_created
    print("[0] sem consentimento: mensagem descartada, nada analisado nem gravado")
    consentimento.accept(ConsentAcceptRequest(protected_person_alias=PESSOA_PROTEGIDA))
    print(f"    consentimento registrado para: {PESSOA_PROTEGIDA}\n")

    for indice, (rotulo, texto) in enumerate(MENSAGENS, start=1):
        antes = len(adapter.alertas)
        resposta = service.handle_webhook(_payload(f"DEMO-{indice}", texto))
        print(f"[{indice}] mensagem ({rotulo}): {texto}")
        print(f"    risco: {resposta.risk_level} (score {resposta.risk_score})")
        print(f"    caso registrado: {'sim, ' + resposta.case_id if resposta.case_created else 'não'}")
        if resposta.guardian_notified:
            alerta = adapter.alertas[antes]
            registro = resposta.outbound_messages[0]
            print(f"    alerta ao contato de confiança: SIMULADO para {registro.to_address_masked}")
            print("    texto do alerta:")
            for linha in alerta.body.splitlines():
                print(f"      | {linha}")
        else:
            print("    alerta ao contato de confiança: não (só risco alto alerta)")
        destinos = {m.to_address for m in adapter.alertas}
        assert REMETENTE not in destinos, "regra cardinal violada: mensagem ao remetente"
        print()

    casos = event_model.repositories.cases.list_all()
    print(f"Casos no console: {len(casos)} · alertas simulados: {len(adapter.alertas)}")
    print("Nenhuma mensagem foi enviada pela rede e nenhuma foi para o remetente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
