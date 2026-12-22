from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Pattern, Tuple

from app.event_model.event_bus import LocalEventBus
from app.event_model.models import (
    BotEventType,
    Message,
    RiskAssessment,
    RiskLevel,
)
from app.event_model.repositories import RiskAssessmentRepository

CASE_CREATION_THRESHOLD = 40
# Calibrated against dataset v1 (docs/metrics_v1.md): the canonical family-scam
# combo (new_number + pix + urgency) scores exactly 65, and the hybrid Policy
# Engine already uses 65 as its auto-alert floor. At 70 the alert recall was 4%
# with 0 false positives; at 65 recall rises with FP still 0 on the dataset.
HIGH_RISK_THRESHOLD = 65


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))
    return without_accents.lower()


@dataclass(frozen=True)
class RiskRule:
    signal: str
    weight: int
    patterns: Tuple[Pattern[str], ...]

    def matches(self, normalized_text: str) -> bool:
        return any(pattern.search(normalized_text) for pattern in self.patterns)


def _patterns(*values: str) -> Tuple[Pattern[str], ...]:
    return tuple(re.compile(value) for value in values)


RISK_RULES = (
    RiskRule(
        signal="urgency",
        weight=20,
        patterns=_patterns(r"\burgent\w*\b", r"\bimediat\w*\b", r"\bagora\b"),
    ),
    RiskRule(
        signal="pix_or_payment",
        weight=25,
        patterns=_patterns(
            r"\bpix\b",
            r"\bpagamento\w*\b",
            r"\bpagar\b",
            r"\bpague\b",
            r"\bpago\b",
            r"\btransfer\w*\b",
            r"\bboleto\b",
        ),
    ),
    RiskRule(
        signal="new_number",
        weight=20,
        patterns=_patterns(
            r"\bnumero novo\b",
            r"\bnovo numero\b",
            r"\btroquei de numero\b",
            r"\bmudei de numero\b",
        ),
    ),
    RiskRule(
        signal="do_not_call",
        weight=25,
        patterns=_patterns(
            r"\bnao lig\w*\b",
            r"\bnao telefon\w*\b",
        ),
    ),
    RiskRule(
        signal="secrecy_request",
        weight=20,
        patterns=_patterns(
            r"\bnao (?:conte|contar|fale|avise)\b",
            r"\bsegredo\b",
        ),
    ),
    RiskRule(
        signal="emotional_pressure",
        weight=15,
        patterns=_patterns(
            r"\bpor favor\b",
            r"\bdesesperad\w*\b",
            r"\bemergencia\b",
            r"\bpreciso muito\b",
            r"\bconfia em mim\b",
        ),
    ),
    RiskRule(
        signal="unknown_link",
        weight=20,
        patterns=_patterns(
            r"https?://",
            r"\bwww\.",
            r"\blink\b",
            # Encurtadores sem "http(s)://" (ex.: "bit.ly/abc"), comuns em golpe.
            r"\b(?:bit\.ly|tinyurl\.com|cutt\.ly|encurtador\.com\.br|is\.gd|goo\.gl|rebrand\.ly)/",
        ),
    ),
    RiskRule(
        signal="password_or_code",
        weight=35,
        patterns=_patterns(r"\bsenha\b", r"\bcodigo\b", r"\btoken\b", r"\botp\b"),
    ),
    # INSS/beneficio: golpe classico contra idosos (falso bloqueio de
    # aposentadoria/beneficio exigindo "atualizacao" de dados/pagamento).
    RiskRule(
        signal="government_benefit_threat",
        weight=25,
        patterns=_patterns(
            r"\binss\b",
            r"\bbeneficio\w*\s+(?:bloquead\w*|suspens\w*|cancelad\w*)\b",
            r"\baposentadoria\s+(?:bloquead\w*|suspens\w*|cancelad\w*)\b",
            r"\bcadastro\s+unico\b",
        ),
    ),
    # Falso banco: "seu cartao/sua conta" + bloqueio. Exige o possessivo de quem
    # fala com o cliente; "meu cartao bloqueou" (a propria pessoa contando) nao pega.
    RiskRule(
        signal="fake_bank",
        weight=30,
        patterns=_patterns(
            r"\b(?:seu|sua) (?:cartao|conta)\b[^.!?]{0,30}"
            r"\b(?:bloquead|clonad|suspens|cancelad|desativad)\w*",
        ),
    ),
    # Premio ou sorteio que a pessoa "ganhou".
    RiskRule(
        signal="prize_lure",
        weight=25,
        patterns=_patterns(
            r"\bvoce (?:ganhou|foi (?:sortead|premiad|contemplad)\w*)\b",
            r"\b(?:seu|receba|resgate)(?: o| seu)? premio\b",
            r"\bfoi (?:sortead|premiad)\w*\b",
        ),
    ),
    # Ameaca judicial falsa: mandado/intimacao/processo usados pra assustar e
    # extorquir pagamento imediato — outro alvo classico de idosos.
    RiskRule(
        signal="fake_legal_threat",
        weight=25,
        patterns=_patterns(
            r"\bmandado de (?:prisao|captura)\b",
            r"\bintimacao judicial\b",
            r"\bprocesso judicial\b",
            r"\boficial de justica\b",
        ),
    ),
)


def matched_rules_for(text: str) -> list[RiskRule]:
    normalized_text = _normalize(text)
    return [rule for rule in RISK_RULES if rule.matches(normalized_text)]


def score_text(text: str) -> int:
    """Score das regras para um texto, o mesmo usado no webhook e no /analyze."""
    return min(100, sum(rule.weight for rule in matched_rules_for(text)))


def risk_level_for_score(score: int) -> RiskLevel:
    if score >= HIGH_RISK_THRESHOLD:
        return RiskLevel.HIGH
    if score >= CASE_CREATION_THRESHOLD:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


class RiskAssessmentService:
    def __init__(
        self,
        repository: RiskAssessmentRepository,
        event_bus: LocalEventBus,
    ) -> None:
        self._repository = repository
        self._event_bus = event_bus

    def assess(self, message: Message) -> RiskAssessment:
        matched_rules = matched_rules_for(message.body)
        raw_score = sum(rule.weight for rule in matched_rules)
        score = min(100, raw_score)
        assessment = RiskAssessment(
            message_id=message.message_id,
            score=score,
            risk_level=risk_level_for_score(score),
            signals=[rule.signal for rule in matched_rules],
            explanation=[
                *[f"{rule.signal}: +{rule.weight}" for rule in matched_rules],
                *(
                    [f"score capped at 100 from {raw_score}"]
                    if raw_score > score
                    else []
                ),
            ],
            case_threshold_reached=score >= CASE_CREATION_THRESHOLD,
        )
        saved = self._repository.save(assessment)
        self._event_bus.publish_type(
            BotEventType.RISK_ASSESSMENT_CREATED,
            aggregate_type="risk_assessment",
            aggregate_id=saved.risk_assessment_id,
            protected_person_id=message.protected_person_id,
            payload={
                "message_id": saved.message_id,
                "score": saved.score,
                "risk_level": saved.risk_level.value,
                "signals": saved.signals,
                "case_threshold_reached": saved.case_threshold_reached,
            },
        )
        return saved
