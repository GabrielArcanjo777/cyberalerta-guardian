from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.agents.orchestrator import GuardianOrchestrator
from app.core.security import check_rate_limit, validate_message_text
from app.intake.models import (
    IntakeAnalyzeRequest,
    IntakeAnalyzeResponse,
    RedactPreviewRequest,
    RedactPreviewResponse,
)
from app.intake.service import IntakeConsentError, IntakeService


def create_intake_router(orchestrator: GuardianOrchestrator) -> APIRouter:
    router = APIRouter(prefix="/intake", tags=["intake"])
    service = IntakeService(orchestrator)

    @router.post("/redact-preview", response_model=RedactPreviewResponse)
    def redact_preview(request: Request, payload: RedactPreviewRequest):
        check_rate_limit(request, bucket="intake")
        return service.redact(validate_message_text(payload.content, field_name="content"))

    @router.post("/analyze", response_model=IntakeAnalyzeResponse)
    def analyze(request: Request, payload: IntakeAnalyzeRequest):
        check_rate_limit(request, bucket="intake")
        payload.content = validate_message_text(payload.content, field_name="content")
        try:
            return service.analyze(payload)
        except IntakeConsentError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    return router
