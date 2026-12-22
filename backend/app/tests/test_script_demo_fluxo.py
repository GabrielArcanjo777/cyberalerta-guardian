"""O script `scripts/demo_fluxo.py` roda o fluxo principal sem rede e sem tocar no remetente."""
from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "demo_fluxo.py"


def _carregar():
    spec = importlib.util.spec_from_file_location("demo_fluxo", SCRIPT)
    modulo = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(modulo)
    return modulo


def test_demo_fluxo_registra_caso_e_simula_alertas_so_de_risco_alto(capsys):
    modulo = _carregar()

    assert modulo.main() == 0

    saida = capsys.readouterr().out
    assert "sem consentimento: mensagem descartada" in saida
    assert "alerta ao contato de confiança: SIMULADO" in saida
    assert "Casos no console: 3 · alertas simulados: 2" in saida
    assert modulo.REMETENTE[-4:] not in saida.split("SIMULADO para", 1)[1].splitlines()[0]


def test_transporte_da_demo_aborta_qualquer_envio_real():
    modulo = _carregar()

    try:
        modulo.TransporteProibido().send_text(to_address="x", body="y")
    except RuntimeError as exc:
        assert "bloqueada" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("o transporte da demo nunca pode enviar")
