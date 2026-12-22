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
from app.whatsapp.channel import WhatsAppSender, mask_address, parse_webhook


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
        inbound = parse_webhook(payload)
        if inbound is None:
            return WebhookResult(outcome="ignored")
        consent = self.consent.active()
        if consent is None:
            return WebhookResult(outcome="no_consent")
        if not self._store.register_message(inbound.message_id):
            return WebhookResult(outcome="duplicate")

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
        case = self._alert(case, analysis)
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

    def _alert(self, case: Case, analysis: Analysis) -> Case:
        if not analysis.alerts:
            return case
        to_address = self.sender.config.trusted_contact
        body = alert_text(case)
        if not to_address:
            alert = Alert(body=body, to_masked="", status="simulated", reason="no_trusted_contact")
        else:
            result = self.sender.send(to_address, body)
            alert = Alert(body=body, to_masked=mask_address(to_address), status=result.status, reason=result.reason)
        return self.cases.add_alert(case, alert)
