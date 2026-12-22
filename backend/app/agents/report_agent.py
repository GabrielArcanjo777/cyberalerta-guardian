from app.schemas.analysis import AnalysisResponse, ReportModel
from app.schemas.report import ReportResponse


class ReportAgent:
    def analyze(self, risk_level: str, scam_type: str, should_alert: bool) -> ReportModel:
        title = "Relatório CyberAlerta Guardian"
        summary = (
            "Nenhum sinal forte de golpe no texto."
            if risk_level == "low"
            else f"Possível golpe: {scam_type}."
        )
        if should_alert:
            agent_decision = "Pausar e avisar o contato de confiança."
        else:
            agent_decision = "Recomendação de monitoramento e verificação adicional."
        recommended_next_step = "Confirmar por ligação no número antigo antes de qualquer pagamento."
        return ReportModel(
            title=title,
            summary=summary,
            agent_decision=agent_decision,
            recommended_next_step=recommended_next_step,
        )

    def generate(self, analysis: AnalysisResponse) -> ReportResponse:
        return ReportResponse(report=analysis.report)

    def generate_from_summary(self) -> ReportResponse:
        return ReportResponse(
            report=ReportModel(
                title="Relatório CyberAlerta Guardian",
                summary="Análise não fornecida. Nenhuma decisão adicional gerada.",
                agent_decision="Relatório padrão gerado.",
                recommended_next_step="Forneca um payload de análise para obter relatório estruturado.",
            )
        )
