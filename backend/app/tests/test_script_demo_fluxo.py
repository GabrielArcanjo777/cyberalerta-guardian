import runpy
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "demo_fluxo.py"


def test_demo_mostra_descarte_casos_e_aviso_simulado(capsys):
    assert runpy.run_path(str(SCRIPT))["main"]() == 0
    saida = capsys.readouterr().out
    assert "Sem consentimento: no_consent" in saida
    assert saida.count("aviso: simulated") == 2
    assert "Casos no painel: 3" in saida
