from app.event_model.risk_assessment_service import HIGH_RISK_THRESHOLD
from app.schemas.analysis import TrustLock


class TrustLockAgent:
    def analyze(self, risk_score: int, scam_type: str) -> TrustLock:
        activated = risk_score >= HIGH_RISK_THRESHOLD
        if activated:
            reason = f"Sinais fortes de golpe: {scam_type}."
            message = "Essa ação está em quarentena até confirmação por outro canal."
        else:
            reason = "Risco moderado ou baixo detectado."
            message = "Monitore e confirme antes de prosseguir."
        return TrustLock(
            activated=activated,
            title="TRUST LOCK ATIVADO" if activated else "TRUST LOCK DESATIVADO",
            reason=reason,
            message=message,
        )
