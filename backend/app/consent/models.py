from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ConsentStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    REVOKED = "revoked"


class ConsentEvent(BaseModel):
    status: ConsentStatus
    at: datetime


class Consent(BaseModel):
    status: ConsentStatus = ConsentStatus.PENDING
    protected_person_alias: str = ""
    guardian_alias: str = ""
    events: list[ConsentEvent] = Field(default_factory=list)


class ConsentAcceptRequest(BaseModel):
    # Vão para o texto do alerta: curtos e numa linha só.
    protected_person_alias: str = Field(min_length=1, max_length=60, pattern=r"^[^\r\n]+$")
    guardian_alias: str = Field(default="Contato de confiança", min_length=1, max_length=60, pattern=r"^[^\r\n]+$")
