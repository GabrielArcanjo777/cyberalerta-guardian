from app.agents.intent_detection_agent import IntentDetectionAgent
from app.agents.manipulation_analysis_agent import ManipulationAnalysisAgent
from app.agents.scam_stage_agent import ScamStageAgent
from app.agents.scam_classification_agent import ScamClassificationAgent
from app.agents.risk_scoring_agent import RiskScoringAgent
from app.agents.trust_evidence_agent import TrustEvidenceAgent
from app.agents.trust_lock_agent import TrustLockAgent
from app.agents.proof_of_trust_agent import ProofOfTrustAgent
from app.agents.intervention_playbook_agent import InterventionPlaybookAgent
from app.agents.trusted_circle_agent import TrustedCircleAgent
from app.agents.report_agent import ReportAgent
from app.agents.recovery_agent import RecoveryAgent
from app.event_model.risk_assessment_service import HIGH_RISK_THRESHOLD
from app.schemas.analysis import AnalysisRequest, AnalysisResponse
from app.schemas.recovery import RecoveryRequest, RecoveryResponse
from app.schemas.report import ReportRequest, ReportResponse


class GuardianOrchestrator:
    def __init__(self) -> None:
        self.intent_agent = IntentDetectionAgent()
        self.manipulation_agent = ManipulationAnalysisAgent()
        self.scam_stage_agent = ScamStageAgent()
        self.scam_classification_agent = ScamClassificationAgent()
        self.risk_scoring_agent = RiskScoringAgent()
        self.trust_evidence_agent = TrustEvidenceAgent()
        self.trust_lock_agent = TrustLockAgent()
        self.proof_of_trust_agent = ProofOfTrustAgent()
        self.intervention_playbook_agent = InterventionPlaybookAgent()
        self.trusted_circle_agent = TrustedCircleAgent()
        self.report_agent = ReportAgent()
        self.recovery_agent = RecoveryAgent()

    def run_analysis(self, request: AnalysisRequest) -> AnalysisResponse:
        dangerous_action = self.intent_agent.analyze(request.action_type, request.message)
        manipulations = self.manipulation_agent.analyze(request.message)
        scam_stage = self.scam_stage_agent.analyze(request.already_acted, request.action_type)
        scam_type = self.scam_classification_agent.analyze(request.channel, request.action_type, request.message)
        risk_score = self.risk_scoring_agent.analyze(request.message, request.already_acted)
        risk_level = self.risk_scoring_agent.determine_level(risk_score)
        if risk_level == "low":
            scam_type = "sem sinais fortes de golpe"
        trust_evidence = self.trust_evidence_agent.analyze(request.action_type, manipulations, risk_score)
        trust_lock = self.trust_lock_agent.analyze(risk_score, scam_type)
        proof_of_trust = self.proof_of_trust_agent.analyze(request.action_type)
        intervention_playbook = self.intervention_playbook_agent.analyze(request.trusted_contact_name)
        trusted_circle_alert = self.trusted_circle_agent.analyze(risk_score, request.trusted_contact_name, request.user_name)
        report = self.report_agent.analyze(risk_level, scam_type, trusted_circle_alert.should_alert)

        if risk_level == "low":
            user_message = (
                f"{request.user_name}, o texto não tem sinais fortes de golpe. "
                "Na dúvida, confirme por ligação antes de agir."
            )
        else:
            user_message = (
                f"{request.user_name}, pare antes de agir. "
                f"Confirme com {request.trusted_contact_name} por um número que você já conhecia."
            )

        return AnalysisResponse(
            risk_score=risk_score,
            risk_level=risk_level,
            dangerous_action=dangerous_action,
            scam_type=scam_type,
            scam_stage=scam_stage,
            manipulations=manipulations,
            trust_evidence=trust_evidence,
            agent_decision_trace=self._build_decision_trace(dangerous_action, manipulations, risk_score),
            trust_lock=trust_lock,
            proof_of_trust=proof_of_trust,
            intervention_playbook=intervention_playbook,
            trusted_circle_alert=trusted_circle_alert,
            user_message=user_message,
            report=report,
        )

    def _build_decision_trace(self, dangerous_action: str, manipulations: list[str], risk_score: int) -> list[dict]:
        decisions = [
            {"agent": "IntentDetectionAgent", "decision": f"Ação perigosa detectada: {dangerous_action}"},
            {"agent": "ManipulationAnalysisAgent", "decision": f"Manipulações detectadas: {', '.join(manipulations) or 'nenhuma'}"},
            {"agent": "RiskScoringAgent", "decision": f"Risco calculado: {risk_score} de 100"},
            {"agent": "TrustLockAgent", "decision": "Pausa ativada" if risk_score >= HIGH_RISK_THRESHOLD else "Pausa não ativada"},
            {"agent": "TrustedCircleAgent", "decision": "Aviso ao contato de confiança recomendado" if risk_score >= HIGH_RISK_THRESHOLD else "Aviso ao contato de confiança opcional"},
        ]
        return decisions

    def run_recovery(self, request: RecoveryRequest) -> RecoveryResponse:
        return self.recovery_agent.analyze(request)

    def generate_report(self, request: ReportRequest) -> ReportResponse:
        if request.analysis is not None:
            return self.report_agent.generate(request.analysis)
        return self.report_agent.generate_from_summary()
