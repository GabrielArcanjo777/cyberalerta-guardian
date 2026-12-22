"""Um motor só: /analyze, chat simulado e webhook usam as mesmas regras e limiares."""

from app.event_model.risk_assessment_service import (
    CASE_CREATION_THRESHOLD,
    HIGH_RISK_THRESHOLD,
    score_text,
)

CRITICAL_THRESHOLD = 81
ALREADY_ACTED_WEIGHT = 10


def score_message(message: str, *, already_acted: bool = False) -> int:
    return min(100, score_text(message) + (ALREADY_ACTED_WEIGHT if already_acted else 0))


def determine_level(score: int) -> str:
    if score >= CRITICAL_THRESHOLD:
        return "critical"
    if score >= HIGH_RISK_THRESHOLD:
        return "high"
    if score >= CASE_CREATION_THRESHOLD:
        return "medium"
    return "low"
