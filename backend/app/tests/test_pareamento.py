"""Uma Evolution falsa que responde como a 2.3.7: 404 para instância que não existe."""
import json

import httpx
import pytest

from app.core.config import config
from app.whatsapp.channel import WhatsAppConfig
from app.whatsapp.pairing import Pairing


class EvolutionFalsa(httpx.BaseTransport):
    def __init__(self, existe=False, estado="close", fora_do_ar=False):
        self.existe, self.estado, self.fora_do_ar = existe, estado, fora_do_ar
        self.webhook = None
        self.chamadas = []

    def handle_request(self, request):
        if self.fora_do_ar:
            raise httpx.ConnectError("recusou")
        caminho = request.url.path
        corpo = json.loads(request.content) if request.content else {}
        self.chamadas.append(f"{request.method} {caminho}")
        assert request.headers["apikey"] == "chave"
        if caminho == "/instance/create":
            assert not self.existe
            assert (corpo["instanceName"], corpo["integration"]) == ("guardian", "WHATSAPP-BAILEYS")
            self.existe, self.webhook = True, corpo["webhook"]
            return httpx.Response(201, json={"instance": {"instanceName": "guardian"}})
        if not self.existe:
            return httpx.Response(404, json={"status": 404})
        if caminho == "/webhook/set/guardian":
            self.webhook = corpo["webhook"]
            return httpx.Response(201, json={})
        if caminho == "/instance/connect/guardian":
            return httpx.Response(200, json={"base64": "data:image/png;base64,QQ==", "code": "x"})
        if caminho == "/instance/connectionState/guardian":
            return httpx.Response(200, json={"instance": {"state": self.estado}})
        return httpx.Response(200, json={})


def parear(evolution, **mudancas):
    base = {"api_url": "http://evolution", "api_key": "chave", "instance_name": "guardian"}
    return Pairing(WhatsAppConfig(**{**base, **mudancas}), transport=evolution)


def test_primeira_vez_cria_a_instancia_liga_o_webhook_e_traz_o_qr(monkeypatch):
    monkeypatch.setattr(config, "evolution_webhook_secret", "segredo")
    evolution = EvolutionFalsa()
    conexao = parear(evolution).qr()
    assert (conexao.state, conexao.qr_base64) == ("connecting", "data:image/png;base64,QQ==")
    assert evolution.webhook == {
        "enabled": True,
        "url": config.evolution_webhook_url,
        "byEvents": False,
        "base64": False,
        "events": ["MESSAGES_UPSERT"],
        "headers": {"X-Evolution-Webhook-Secret": "segredo"},
    }


def test_atualizar_o_qr_nao_cria_de_novo():
    evolution = EvolutionFalsa()
    pairing = parear(evolution)
    pairing.qr()
    pairing.qr()
    assert evolution.chamadas.count("POST /instance/create") == 1
    assert evolution.chamadas.count("POST /webhook/set/guardian") == 1


def test_instancia_ja_conectada_recebe_o_webhook_e_nao_pede_qr():
    evolution = EvolutionFalsa(existe=True, estado="open")
    conexao = parear(evolution).qr()
    assert conexao.is_open and conexao.qr_base64 is None
    assert evolution.webhook["url"].endswith("/webhook/evolution")
    assert "GET /instance/connect/guardian" not in evolution.chamadas


def test_consultar_o_estado_nao_cria_nada():
    evolution = EvolutionFalsa()
    assert parear(evolution).state().state == "close"
    assert evolution.existe is False


def test_reconectar_reinicia_e_traz_outro_qr():
    evolution = EvolutionFalsa(existe=True)
    assert parear(evolution).reconnect().qr_base64
    assert "POST /instance/restart/guardian" in evolution.chamadas


@pytest.mark.parametrize(
    ("evolution", "mudancas", "estado"),
    [(EvolutionFalsa(fora_do_ar=True), {}, "unreachable"), (EvolutionFalsa(), {"api_key": None}, "not_configured")],
)
def test_sem_evolution_explica_em_vez_de_quebrar(evolution, mudancas, estado):
    assert parear(evolution, **mudancas).qr().state == estado
