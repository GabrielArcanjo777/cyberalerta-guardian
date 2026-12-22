from __future__ import annotations

from app.agents.orchestrator import GuardianOrchestrator
from app.hybrid.pii import sanitize_for_llm
from app.intake.models import (
    IntakeAnalyzeRequest,
    IntakeAnalyzeResponse,
    PrivacyReport,
    RedactPreviewResponse,
)
from app.schemas.analysis import AnalysisRequest


class IntakeConsentError(ValueError):
    """A pessoa nao marcou que quer compartilhar o trecho."""


class IntakeService:
    """Analise de um trecho colado pela propria pessoa. Nada e gravado."""

    def __init__(self, orchestrator: GuardianOrchestrator) -> None:
        self._orchestrator = orchestrator

    def redact(self, content: str) -> RedactPreviewResponse:
        result = sanitize_for_llm(content)
        # A tag [CODIGO] casaria com a regra "password_or_code" e viraria um sinal
        # que nao estava no texto; aqui o numero mascarado precisa ser neutro.
        return RedactPreviewResponse(
            original_length=len(content),
            redacted_content=result.text.replace("[CODIGO]", "[NUMERO]"),
            items_masked=["NUMERO" if tag == "CODIGO" else tag for tag in result.redactions],
        )

    def analyze(self, request: IntakeAnalyzeRequest) -> IntakeAnalyzeResponse:
        if not request.user_consent:
            raise IntakeConsentError("Marque o consentimento para analisar o trecho.")

        preview = self.redact(request.content)
        masked = request.redaction_requested
        text = preview.redacted_content if masked else request.content
        analysis = self._orchestrator.run_analysis(
            AnalysisRequest(
                user_name=request.user_name,
                age_group="not_informed",
                trusted_contact_name=request.trusted_contact_name,
                trusted_contact_relation="contato de confianca",
                action_type=request.action_type,
                channel=request.channel,
                message=text,
                already_acted=False,
            )
        )
        return IntakeAnalyzeResponse(
            analysis=analysis,
            privacy_report=PrivacyReport(
                consent_verified=True,
                redaction_applied=masked,
                channel=request.channel,
                sensitive_items_masked=preview.items_masked if masked else [],
                message="Analise feita so com o trecho enviado. O texto nao foi gravado.",
            ),
            redacted_content=text,
        )
