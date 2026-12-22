from app.agents.trust_lock_agent import TrustLockAgent
from app.agents.trust_evidence_agent import TrustEvidenceAgent
from app.agents.recovery_agent import RecoveryAgent


def test_trust_lock_agent_activates_on_high_risk():
    agent = TrustLockAgent()
    trust_lock = agent.analyze(85, "falso familiar pedindo Pix")
    assert trust_lock.activated is True
    assert "TRUST LOCK ATIVADO" in trust_lock.title
    assert "quarentena" in trust_lock.message.lower()


def test_trust_evidence_agent_returns_confidence_and_evidence():
    agent = TrustEvidenceAgent()
    evidence = agent.analyze("pix", ["vinculo familiar", "urgencia", "numero novo"], 70)
    assert evidence.confidence == 70
    assert "Pedido de Pix" in evidence.evidence
    assert "Urgência emocional" in evidence.evidence
    assert "Número novo ou identidade não verificada" in evidence.evidence
    assert "Pedido para não ligar" not in evidence.evidence


def test_recovery_agent_builds_conditional_checklist():
    agent = RecoveryAgent()
    response = agent.analyze(
        type("Req", (), {
            "paid": True,
            "clicked_link": True,
            "shared_documents": False,
            "shared_password": True,
            "installed_app": False,
            "shared_sms_code": False,
            "incident_type": None,
            "already_paid": False,
            "amount": None,
            "payment_method": None,
            "bank_name": None,
            "has_shared_password": False,
            "has_installed_remote_app": False,
            "has_clicked_link": False,
            "has_sent_code": False,
            "source": "whatsapp",
            "n8n_execution_id": None,
            "case_id": None,
        })()
    )
    assert any("Contactar instituição financeira" in item for item in response.checklist)
    assert any("Não acesse o link novamente" in item for item in response.checklist)
    assert any("Altere senhas" in item for item in response.checklist)
