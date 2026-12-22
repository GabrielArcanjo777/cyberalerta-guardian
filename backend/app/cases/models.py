from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CaseStatus(str, Enum):
    OPEN = "open"
    CONFIRMED_SCAM = "confirmed_scam"
    FALSE_ALARM = "false_alarm"


class Signal(BaseModel):
    id: str
    label: str
    weight: int


class Alert(BaseModel):
    """Aviso ao contato de confiança. O remetente da mensagem nunca é destino."""

    body: str
    to_masked: str
    status: str  # sent | simulated | failed
    reason: str | None = None
    at: datetime = Field(default_factory=utc_now)


class HistoryEntry(BaseModel):
    text: str
    at: datetime = Field(default_factory=utc_now)


class Case(BaseModel):
    case_id: str = Field(default_factory=lambda: f"case-{uuid4().hex[:12]}")
    is_test: bool = False
    status: CaseStatus = CaseStatus.OPEN
    protected_person_alias: str
    guardian_alias: str
    # None quando STORE_FULL_MESSAGE=false: o caso existe, o texto não é guardado.
    message: str | None
    marks: list[tuple[int, int]] = Field(default_factory=list)
    score: int
    level: str
    signals: list[Signal]
    steps: list[str]
    alert: Alert | None = None
    history: list[HistoryEntry] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class SignalCount(BaseModel):
    label: str
    cases: int


class Summary(BaseModel):
    total: int
    open: int
    high: int
    confirmed_scam: int
    false_alarm: int
    test: int
    by_signal: list[SignalCount]


class CaseList(BaseModel):
    summary: Summary
    cases: list[Case]


class DecisionRequest(BaseModel):
    status: CaseStatus
