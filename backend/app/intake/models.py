from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel, Field

from app.schemas.analysis import AnalysisResponse

IntakeChannel = Literal["manual_text"]


class RedactPreviewRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class RedactPreviewResponse(BaseModel):
    original_length: int
    redacted_content: str
    items_masked: List[str]


class IntakeAnalyzeRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    user_consent: bool
    redaction_requested: bool = True
    channel: IntakeChannel = "manual_text"
    user_name: str = Field(default="Pessoa protegida", max_length=80)
    trusted_contact_name: str = Field(default="Contato de confianca", max_length=80)
    action_type: str = Field(default="pix", max_length=40)


class PrivacyReport(BaseModel):
    consent_verified: bool
    redaction_applied: bool
    channel: IntakeChannel
    sensitive_items_masked: List[str]
    monitoring: bool = False
    message: str


class IntakeAnalyzeResponse(BaseModel):
    analysis: AnalysisResponse
    privacy_report: PrivacyReport
    redacted_content: str
