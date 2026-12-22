"""O caminho inteiro: consentimento, regras, caso e aviso ao contato de confiança."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel

from app.cases import Alert, Case, CaseService
from app.consent import ConsentService
from app.core.config import config
from app.rules import Analysis, analyze
from app.storage import Storage, storage
from app.whatsapp.channel import WhatsAppSender, mask_address, parse_webhook, same_phone


class WebhookResult(BaseModel):
    outcome: str  # ignored | no_consent | duplicate | no_risk | case
    score: int | None = None
    case_id: str | None = None
    alert: str | None = None


def alert_text(case: Case) -> str:
    signals = ", ".join(signal.label for signal in case.signals)
    return (
        f"Alerta Guardian: {case.protected_person_alias} recebeu uma mensagem com sinais de golpe ({signals}). "
        f"Ligue agora e peça para não pagar nem passar código. Caso {case.case_id}."
    )


class GuardianService:
    def __init__(
        self,
        *,
        store: Storage = storage,
        sender: WhatsAppSender | None = None,
        keep_message: bool | None = None,
    ) -> None:
        self._store = store
        self._keep_message = keep_message
        self.consent = ConsentService(store)
        self.cases = CaseService(store)
        self.sender = sender or WhatsAppSender()

    def handle_webhook(self, payload: Mapping[str, Any]) -> WebhookResult:
        # A autorização vem antes de ler a mensagem.
        consent = self.consent.active()
        if consent is None:
            return WebhookResult(outcome="no_consent")
        inbound = parse_webhook(payload)
        if inbound is None:
            return WebhookResult(outcome="ignored")
        if not self._store.register_message(inbound.message_id):
            return WebhookResult(outcome="duplicate")

        try:
            analysis = analyze(inbound.text)
            if not analysis.opens_case:
                return WebhookResult(outcome="no_risk", score=analysis.score)
            keep = config.store_full_message if self._keep_message is None else self._keep_message
            case = self.cases.open(
                analysis,
                message=inbound.text if keep else None,
                protected_person_alias=consent.protected_person_alias,
                guardian_alias=consent.guardian_alias,
            )
        except Exception:
            # Se chegar de novo, a mensagem não pode ser tratada como repetida.
            self._store.forget_message(inbound.message_id)
            raise
        case = self._alert(case, analysis, inbound.senders)
        return WebhookResult(
            outcome="case",
            score=case.score,
            case_id=case.case_id,
            alert=case.alert.status if case.alert else None,
        )

    def add_test_case(self, message: str, *, person: str, guardian: str) -> Case | None:
        """Mesmas regras e mesmo texto de aviso, mas o envio nunca chega à rede."""
        analysis = analyze(message)
        if not analysis.opens_case:
            return None
        case = self.cases.open(
            analysis, message=message, protected_person_alias=person, guardian_alias=guardian, is_test=True
        )
        if not analysis.alerts:
            return case
        return self.cases.add_alert(
            case, Alert(body=alert_text(case), to_masked="teste", status="simulated", reason="test_case")
        )

    def _alert(self, case: Case, analysis: Analysis, senders: tuple[str, ...]) -> Case:
        if not analysis.alerts:
            return case
        to_address = self.sender.config.trusted_contact
        body = alert_text(case)
        if not to_address:
            alert = Alert(body=body, to_masked="", status="simulated", reason="no_trusted_contact")
        else:
            alert = Alert(body=body, to_masked=mask_address(to_address), status="failed", reason="interrupted")
            if any(same_phone(sender, to_address) for sender in senders):
                # Conta do contato clonada: avisar seria responder ao golpista.
                alert = alert.model_copy(update={"reason": "sender_is_contact"})
            else:
                # Se o Guardian cair durante o envio, o caso não pode dizer que ninguém tentou.
                self.cases.set_alert(case, alert)
                result = self.sender.send(to_address, body)
                alert = alert.model_copy(update={"status": result.status, "reason": result.reason})
        return self.cases.add_alert(case, alert)
