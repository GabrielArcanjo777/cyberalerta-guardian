"""Roda o caminho inteiro em memória, sem rede: mensagem, sinais, caso e aviso simulado.

Uso, dentro de backend/:  python scripts/demo_fluxo.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["CYBERALERTA_DISABLE_DOTENV"] = "1"
os.environ["STORAGE_BACKEND"] = "memory"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.consent import ConsentAcceptRequest
from app.storage import Storage
from app.whatsapp.channel import WhatsAppConfig, WhatsAppSender
from app.whatsapp.service import GuardianService

MENSAGENS = [
    "Mãe, troquei de número. Preciso fazer um Pix urgente.",
    "Banco XYZ: seu cartão foi bloqueado. Envie o código do SMS para desbloquear.",
    "Você ganhou um prêmio! Resgate aqui: bit.ly/xz9-premio",
    "Oi, chego em casa umas 19h. Beijo!",
]


class SemRede:
    def send_text(self, **_: object) -> None:
        raise RuntimeError("a demo tentou enviar uma mensagem de verdade")


def _webhook(message_id: str, text: str) -> dict:
    return {
        "event": "messages.upsert",
        "data": {"key": {"id": message_id, "fromMe": False}, "message": {"conversation": text}},
    }


def main() -> int:
    guardian = GuardianService(
        store=Storage(),
        sender=WhatsAppSender(WhatsAppConfig(trusted_contact="5511888882222", dry_run=True), SemRede()),
        keep_message=True,
    )

    print("Sem consentimento:", guardian.handle_webhook(_webhook("m0", MENSAGENS[0])).outcome)
    guardian.consent.accept(ConsentAcceptRequest(protected_person_alias="Dona Lúcia", guardian_alias="Gabriel"))
    for number, text in enumerate(MENSAGENS, start=1):
        result = guardian.handle_webhook(_webhook(f"m{number}", text))
        print(f"\n{text}\n  {result.score} pontos, {result.outcome}, aviso: {result.alert or 'não'}")
        if result.case_id:
            case = guardian.cases.get(result.case_id)
            print("  sinais:", ", ".join(f"{s.label} +{s.weight}" for s in case.signals))
            if case.alert:
                print("  texto do aviso:", case.alert.body)
    print(f"\nCasos no painel: {guardian.cases.list().summary.total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
