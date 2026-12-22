from app.event_model.risk_assessment_service import HIGH_RISK_THRESHOLD
from app.schemas.analysis import TrustedCircleAlert


class TrustedCircleAgent:
    def analyze(self, risk_score: int, contact_name: str, user_name: str) -> TrustedCircleAlert:
        should_alert = risk_score >= HIGH_RISK_THRESHOLD
        message = (
            f"{contact_name}, {user_name} recebeu uma mensagem com sinais fortes de golpe. "
            "Ligue agora, antes de qualquer pagamento ou envio de dados."
        )
        return TrustedCircleAlert(
            should_alert=should_alert,
            contact_name=contact_name,
            message=message,
        )
