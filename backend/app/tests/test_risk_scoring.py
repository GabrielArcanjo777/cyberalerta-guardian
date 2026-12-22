import pytest

from app.agents.risk_scoring_agent import RiskScoringAgent


def test_golpe_com_varios_sinais_e_critico():
    agent = RiskScoringAgent()
    score = agent.analyze("Mae, troquei de numero. Faz um Pix urgente e nao liga agora.")
    assert agent.determine_level(score) == "critical"


def test_quem_ja_agiu_soma_dez_pontos():
    agent = RiskScoringAgent()
    texto = "Faz um Pix urgente."
    assert agent.analyze(texto, already_acted=True) == agent.analyze(texto) + 10


@pytest.mark.parametrize(
    ("score", "nivel"),
    [(0, "low"), (39, "low"), (40, "medium"), (64, "medium"), (65, "high"), (80, "high"), (81, "critical")],
)
def test_niveis_seguem_os_limiares_do_webhook(score, nivel):
    assert RiskScoringAgent().determine_level(score) == nivel
