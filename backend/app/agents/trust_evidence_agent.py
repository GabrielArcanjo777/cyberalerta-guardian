from typing import List

from app.schemas.analysis import TrustEvidence

_EVIDENCE_BY_MANIPULATION = (
    ("urgencia", "Urgência emocional"),
    ("pedido para nao ligar", "Pedido para não ligar"),
    ("vinculo familiar", "Alegação de parentesco"),
    ("numero novo", "Número novo ou identidade não verificada"),
)


class TrustEvidenceAgent:
    """Lista so o que foi encontrado no texto; a confianca e o proprio score."""

    def analyze(self, action_type: str, manipulations: List[str], risk_score: int) -> TrustEvidence:
        evidence = ["Pedido de Pix"] if action_type.lower() == "pix" else []
        evidence.extend(text for key, text in _EVIDENCE_BY_MANIPULATION if key in manipulations)
        return TrustEvidence(confidence=risk_score, evidence=evidence)
