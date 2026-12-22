"""O arquivo conferencia.jsonl é lido aqui e no app Android: os dois têm que dar os mesmos pontos."""
import json
from pathlib import Path

import pytest

from app import rules
from app.rules import ALERT_THRESHOLD, CASE_THRESHOLD, RULES, analyze

RAIZ = Path(__file__).resolve().parents[3]
CONFERENCIA = [
    json.loads(linha)
    for linha in (Path(rules.__file__).parent / "conferencia" / "conferencia.jsonl").read_text(encoding="utf-8").splitlines()
]


def test_pontos_e_sinais_de_todas_as_mensagens():
    diferentes = [
        item["id"]
        for item in CONFERENCIA
        if (analyze(item["texto"]).score, [r.id for r in analyze(item["texto"]).rules]) != (item["pontos"], item["sinais"])
    ]
    assert len(CONFERENCIA) >= 311
    assert diferentes == []


def test_qualidade_no_conjunto_de_teste():
    golpes = [analyze(i["texto"]).score for i in CONFERENCIA if i["golpe"] is True]
    comuns = [analyze(i["texto"]).score for i in CONFERENCIA if i["golpe"] is False]
    assert (len(golpes), len(comuns)) == (150, 155)
    # Números do README. Se uma regra mudar, eles mudam junto.
    assert sum(s >= ALERT_THRESHOLD for s in golpes) == 20
    assert sum(s >= ALERT_THRESHOLD for s in comuns) == 0
    assert sum(s >= CASE_THRESHOLD for s in golpes) == 92
    assert sum(s >= CASE_THRESHOLD for s in comuns) == 3


def test_site_usa_o_mesmo_arquivo_de_regras():
    # O GitHub Pages só publica docs/. Se mudar uma regra: cp backend/app/rules/regras/regras.json docs/
    original = Path(rules.__file__).parent / "regras" / "regras.json"
    assert (RAIZ / "docs" / "regras.json").read_bytes() == original.read_bytes()


@pytest.mark.parametrize(
    ("texto", "trechos"),
    [
        ("Mãe, troquei de número. Preciso fazer um Pix urgente.", ["troquei de número", "Pix", "urgente"]),
        ("🚨🚨 URGENTE: faça o PIX já", ["URGENTE", "PIX"]),
        ("Oi, beijo!", []),
    ],
)
def test_marca_os_trechos_no_texto_original(texto, trechos):
    utf16 = texto.encode("utf-16-le")
    assert [utf16[a * 2 : b * 2].decode("utf-16-le") for a, b in analyze(texto).marks] == trechos


@pytest.mark.parametrize(
    ("texto", "sinal"),
    [
        ("Meu cartão foi bloqueado, vou passar na agência amanhã.", "fake_bank"),
        ("Seu cartão novo chegou aqui em casa, passa pra buscar.", "fake_bank"),
        ("Sua conta deu 42 reais, já paguei.", "fake_bank"),
        ("O filme ganhou o prêmio de melhor roteiro.", "prize_lure"),
        ("Saiu o resultado do sorteio do amigo oculto?", "prize_lure"),
    ],
)
def test_conversa_comum_nao_dispara(texto, sinal):
    assert sinal not in {rule.id for rule in analyze(texto).rules}


def test_todo_caso_diz_o_que_fazer():
    for rule in RULES:
        assert rule.label and rule.weight > 0
    assert analyze("Troquei de número, faz um Pix urgente").steps == [
        "Não pague, não clique e não responda agora.",
        "Ligue para a pessoa no número antigo, o que você já tinha salvo.",
    ]
    assert len(analyze("oi").steps) == 1
