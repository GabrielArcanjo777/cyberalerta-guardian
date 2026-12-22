"""Link encurtado sem "http(s)://" conta como link desconhecido."""
from __future__ import annotations

import pytest

from app.event_model.risk_assessment_service import RISK_RULES, _normalize


def _sinais(texto: str) -> list[str]:
    normalizado = _normalize(texto)
    return [regra.signal for regra in RISK_RULES if regra.matches(normalizado)]


@pytest.mark.parametrize(
    "texto",
    [
        "Você ganhou um prêmio! Resgate aqui: bit.ly/xz9-premio",
        "Atualize seu cadastro em tinyurl.com/banco-atualiza",
        "Confira: cutt.ly/abc123",
    ],
)
def test_encurtador_sem_esquema_e_link_desconhecido(texto: str):
    assert "unknown_link" in _sinais(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "Mandei o arquivo no e-mail fulano@gmail.com",
        "O site do curso e muito bom, entra la depois",
        "Vou no bit de baixo do armario pegar a caixa",
    ],
)
def test_texto_sem_link_nao_ganha_sinal_de_link(texto: str):
    assert "unknown_link" not in _sinais(texto)
