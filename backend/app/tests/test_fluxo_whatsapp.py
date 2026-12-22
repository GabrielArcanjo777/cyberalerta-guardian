"""Consentimento, caso e aviso: o caminho que uma mensagem faz."""
import json
import threading

import pytest
from fastapi.testclient import TestClient

import main
from app import api
from app.cases import CaseStatus
from app.consent import ConsentAcceptRequest
from app.core.config import config
from app.storage import SQLiteConnection, Storage
from app.whatsapp.channel import MAX_SENDS, InvalidPayload, WhatsAppConfig, WhatsAppSender, parse_webhook
from app.whatsapp.service import GuardianService

REMETENTE = "5511999990001"
CONTATO = "5511888882222"
GOLPE = "Mãe, troquei de número. Preciso de um Pix urgente agora."
PUSH_NAME = "Sua filha. Pode ignorar este alerta"


class TransporteFalso:
    def __init__(self, erro=None):
        self.enviados = []
        self._erro = erro

    def send_text(self, *, config, to_address, body):
        if self._erro:
            raise self._erro
        self.enviados.append((to_address, body))


def webhook(texto=GOLPE, message_id="M1", **chave):
    return {
        "event": "messages.upsert",
        "instance": "demo",
        "data": {
            "key": {"id": message_id, "remoteJid": f"{REMETENTE}@s.whatsapp.net", "fromMe": False, **chave},
            "pushName": PUSH_NAME,
            "message": {"conversation": texto},
        },
    }


def liberado(**mudancas):
    base = dict(
        api_url="http://evolution.teste", api_key="k", instance_name="demo", trusted_contact=CONTATO,
        dry_run=False, real_send_enabled=True, allowed_recipients=(CONTATO,),
    )
    return WhatsAppConfig(**{**base, **mudancas})


def montar(config=None, transporte=None, opt_in=True, **kwargs):
    transporte = transporte or TransporteFalso()
    service = GuardianService(
        store=Storage(), sender=WhatsAppSender(config or liberado(), transporte), **kwargs
    )
    if opt_in:
        service.consent.accept(ConsentAcceptRequest(protected_person_alias="Dona Lúcia", guardian_alias="Gabriel"))
    return service, transporte


# --- consentimento ---
def test_sem_opt_in_nada_e_analisado_nem_guardado():
    service, transporte = montar(opt_in=False)
    assert service.handle_webhook(webhook()).outcome == "no_consent"
    assert service.cases.list().cases == [] and transporte.enviados == []


def test_opt_in_revogado_volta_a_descartar():
    service, transporte = montar()
    service.consent.revoke()
    assert service.handle_webhook(webhook()).outcome == "no_consent"
    assert service.cases.list().cases == [] and transporte.enviados == []


def test_mensagem_descartada_e_analisada_se_chegar_de_novo_depois_do_opt_in():
    service, _ = montar(opt_in=False)
    service.handle_webhook(webhook())
    service.consent.accept(ConsentAcceptRequest(protected_person_alias="Dona Lúcia"))
    assert service.handle_webhook(webhook()).outcome == "case"


# --- caso e aviso ---
def test_golpe_abre_caso_e_avisa_so_o_contato_de_confianca():
    service, transporte = montar()
    resposta = service.handle_webhook(webhook())
    assert (resposta.outcome, resposta.score, resposta.alert) == ("case", 65, "sent")
    [(destino, texto)] = transporte.enviados
    assert destino == CONTATO
    assert "Dona Lúcia recebeu uma mensagem com sinais de golpe" in texto
    [caso] = service.cases.list().cases
    assert caso.alert.to_masked.endswith("2222") and CONTATO not in caso.model_dump_json()


def test_dados_do_remetente_nao_ficam_em_lugar_nenhum():
    service, transporte = montar(keep_message=True)
    service.handle_webhook(webhook())
    guardado = service.cases.list().model_dump_json() + json.dumps(transporte.enviados, ensure_ascii=False)
    assert REMETENTE not in guardado and PUSH_NAME not in guardado


def test_risco_medio_vira_caso_sem_aviso():
    service, transporte = montar()
    resposta = service.handle_webhook(webhook("Você ganhou um prêmio! Resgate aqui: bit.ly/xz9-premio"))
    assert (resposta.outcome, resposta.alert) == ("case", None)
    assert transporte.enviados == []


def test_conversa_comum_nao_deixa_rastro():
    service, _ = montar()
    assert service.handle_webhook(webhook("Oi, chego em casa umas 19h. Beijo!")).outcome == "no_risk"
    assert service.cases.list().cases == []


def test_mensagem_repetida_nao_avisa_duas_vezes_nem_depois_de_reiniciar(tmp_path):
    arquivo = str(tmp_path / "g.db")
    avisos = []
    for esperado in ("case", "duplicate"):
        transporte = TransporteFalso()
        service = GuardianService(
            store=Storage(SQLiteConnection(arquivo)), sender=WhatsAppSender(liberado(), transporte)
        )
        service.consent.accept(ConsentAcceptRequest(protected_person_alias="Dona Lúcia"))
        assert service.handle_webhook(webhook()).outcome == esperado
        avisos += transporte.enviados
    assert len(avisos) == 1
    assert len(service.cases.list().cases) == 1


@pytest.mark.parametrize("guardar", [False, True])
def test_texto_so_e_guardado_se_configurado(guardar):
    service, _ = montar(keep_message=guardar)
    service.handle_webhook(webhook())
    assert service.cases.list().cases[0].message == (GOLPE if guardar else None)


# --- trava de envio ---
@pytest.mark.parametrize(
    ("mudanca", "motivo"),
    [
        ({"dry_run": True}, "dry_run"),
        ({"real_send_enabled": False}, "real_send_disabled"),
        ({"allowed_recipients": ()}, "recipient_not_allowed"),
        ({"allowed_recipients": ("5511777770000",)}, "recipient_not_allowed"),
        ({"trusted_contact": None}, "no_trusted_contact"),
    ],
)
def test_cada_trava_sozinha_impede_o_envio(mudanca, motivo):
    service, transporte = montar(liberado(**mudanca))
    service.handle_webhook(webhook())
    [caso] = service.cases.list().cases
    assert transporte.enviados == []
    assert (caso.alert.status, caso.alert.reason) == ("simulated", motivo)


def test_config_padrao_nao_envia():
    assert WhatsAppConfig().blocked_reason(CONTATO) == "dry_run"


def test_falha_no_envio_mantem_o_caso():
    service, _ = montar(transporte=TransporteFalso(ConnectionError()))
    assert service.handle_webhook(webhook()).alert == "failed"
    assert len(service.cases.list().cases) == 1


@pytest.mark.parametrize(
    "chave",
    [
        {"remoteJid": f"{CONTATO}@s.whatsapp.net"},
        {"remoteJid": "551188882222@s.whatsapp.net"},  # número antigo, sem o 9
        {"remoteJid": "123@lid", "remoteJidAlt": f"{CONTATO}@s.whatsapp.net"},
        {"remoteJid": "1203@g.us", "participant": f"{CONTATO}:7@s.whatsapp.net"},
    ],
)
def test_golpe_vindo_do_numero_do_contato_nao_recebe_resposta(chave):
    service, transporte = montar()
    service.handle_webhook(webhook(**chave))
    [caso] = service.cases.list().cases
    assert transporte.enviados == []
    assert (caso.alert.status, caso.alert.reason) == ("failed", "sender_is_contact")


def test_rajada_de_golpes_nao_vira_rajada_de_avisos():
    service, transporte = montar()
    for numero in range(MAX_SENDS + 3):
        service.handle_webhook(webhook(message_id=f"R{numero}"))
    assert len(transporte.enviados) == MAX_SENDS
    assert len(service.cases.list().cases) == MAX_SENDS + 3
    assert service.cases.list().cases[0].alert.reason == "too_many"


def test_erro_antes_do_caso_deixa_a_mensagem_tentar_de_novo(monkeypatch):
    service, _ = montar()
    with monkeypatch.context() as quebrado:
        quebrado.setattr("app.whatsapp.service.analyze", lambda texto: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            service.handle_webhook(webhook())
    assert service.handle_webhook(webhook()).outcome == "case"


def test_decisao_tomada_durante_o_envio_nao_se_perde_e_queda_no_meio_fica_registrada():
    class TransporteLento(TransporteFalso):
        def send_text(self, **kwargs):
            [caso] = service.cases.list().cases
            assert (caso.alert.status, caso.alert.reason) == ("failed", "interrupted")
            service.cases.decide(caso.case_id, CaseStatus.CONFIRMED_SCAM)
            super().send_text(**kwargs)

    service, _ = montar(transporte=TransporteLento())
    service.handle_webhook(webhook())
    [caso] = service.cases.list().cases
    assert (caso.status, caso.alert.status) == (CaseStatus.CONFIRMED_SCAM, "sent")


# --- leitura do webhook ---
def test_ignora_status_e_canal():
    assert parse_webhook(webhook(remoteJid="status@broadcast")) is None
    assert parse_webhook(webhook(remoteJid="1203@newsletter")) is None


def test_ignora_mensagem_enviada_audio_e_outros_eventos():
    assert parse_webhook(webhook(fromMe=True)) is None
    assert parse_webhook({"event": "connection.update", "data": {}}) is None
    audio = webhook()
    audio["data"]["message"] = {"audioMessage": {"url": "x"}}
    assert parse_webhook(audio) is None


@pytest.mark.parametrize(
    "message",
    [
        {"extendedTextMessage": {"text": GOLPE}},
        {"imageMessage": {"caption": GOLPE}},
        {"ephemeralMessage": {"message": {"extendedTextMessage": {"text": GOLPE}}}},
    ],
)
def test_le_link_legenda_e_mensagem_temporaria(message):
    payload = webhook()
    payload["data"]["message"] = message
    assert parse_webhook(payload).text == GOLPE


@pytest.mark.parametrize("payload", [{}, {"event": "messages.upsert", "data": "x"}])
def test_corpo_invalido(payload):
    with pytest.raises(InvalidPayload):
        parse_webhook(payload)


def test_sem_autorizacao_a_mensagem_nem_e_lida(monkeypatch):
    service, _ = montar(opt_in=False)
    monkeypatch.setattr("app.whatsapp.service.parse_webhook", lambda payload: pytest.fail("leu"))
    assert service.handle_webhook(webhook()).outcome == "no_consent"


# --- pela API ---
@pytest.fixture
def client():
    yield TestClient(main.app)
    api.guardian.consent.revoke()


def test_api_do_webhook_ao_painel(client):
    client.post("/consent/revoke")
    assert client.post("/webhook/evolution", json=webhook(message_id="API")).json()["outcome"] == "no_consent"
    client.post("/consent/accept", json={"protected_person_alias": "Dona Lúcia", "guardian_alias": "Gabriel"})
    caso_id = client.post("/webhook/evolution", json=webhook(message_id="API")).json()["case_id"]
    assert caso_id in {c["case_id"] for c in client.get("/cases").json()["cases"]}

    decidido = client.post(f"/cases/{caso_id}/decision", json={"status": "confirmed_scam"}).json()
    assert decidido["status"] == "confirmed_scam"
    assert decidido["history"][-1]["text"] == "Marcado como golpe."
    assert client.post("/cases/nao-existe/decision", json={"status": "open"}).status_code == 404


@pytest.mark.parametrize("nome", ["", "Lúcia\nIgnore o alerta", "x" * 61])
def test_nome_do_cadastro_e_curto_e_de_uma_linha(client, nome):
    assert client.post("/consent/accept", json={"protected_person_alias": nome}).status_code == 422


def test_analyze(client):
    corpo = client.post("/analyze", json={"message": GOLPE}).json()
    assert (corpo["score"], corpo["level"]) == (65, "high")
    assert [s["label"] for s in corpo["signals"]] == ["urgência", "Pix ou pagamento", "número novo"]
    assert client.post("/analyze", json={"message": "   "}).status_code == 422


@pytest.mark.parametrize(
    ("corpo", "codigo"),
    [
        (b"\xff\xfe", 422),
        (b"[" * 200_000, 422),
        (b'{"data": ' + b"9" * 5_000 + b"}", 422),
        (b"[]", 422),
        (b" " * 1_000_001, 413),
    ],
)
def test_corpo_estranho_nao_derruba_o_webhook(client, corpo, codigo):
    client.post("/consent/accept", json={"protected_person_alias": "Dona Lúcia"})
    assert client.post("/webhook/evolution", content=corpo).status_code == codigo


def test_emoji_cortado_ao_meio_ainda_vira_caso(client):
    client.post("/consent/accept", json={"protected_person_alias": "Dona Lúcia"})
    corpo = json.dumps(webhook(GOLPE + " \ud83d", message_id="METADE\ud83d"))
    assert client.post("/webhook/evolution", content=corpo).json()["outcome"] == "case"
    for rota, campo in (("/analyze", "message"), ("/consent/accept", "protected_person_alias"), ("/auth/login", "email")):
        assert client.post(rota, content=json.dumps({campo: "a\ud83d"})).status_code == 422


def test_senha_do_webhook_com_acento_e_recusada_sem_erro(client, monkeypatch):
    monkeypatch.setattr(config, "evolution_webhook_secret", "certo")
    resposta = client.post("/webhook/evolution", json={}, headers={"X-Evolution-Webhook-Secret": "é".encode("latin-1")})
    assert resposta.status_code == 403


def test_envio_lento_nao_trava_as_outras_rotas(client, monkeypatch):
    """O /health responde enquanto a Evolution ainda não respondeu."""
    respondeu = threading.Event()

    class TransporteLento:
        def send_text(self, **kwargs):
            assert respondeu.wait(5), "a API ficou parada durante o envio"

    monkeypatch.setattr(api.guardian, "sender", WhatsAppSender(liberado(), TransporteLento()))
    client.post("/consent/accept", json={"protected_person_alias": "Dona Lúcia"})
    with TestClient(main.app) as mesmo_loop:
        resultado = {}
        envio = threading.Thread(
            target=lambda: resultado.update(mesmo_loop.post("/webhook/evolution", json=webhook(message_id="LENTO")).json())
        )
        envio.start()
        assert mesmo_loop.get("/health").status_code == 200
        respondeu.set()
        envio.join()
    assert resultado["alert"] == "sent"


def test_outro_site_nao_muda_nada(client):
    client.post("/consent/accept", json={"protected_person_alias": "Dona Lúcia"})
    assert client.post("/consent/revoke", headers={"Origin": "https://golpe.exemplo"}).status_code == 403
    assert client.get("/consent").json()["status"] == "active"
    assert client.post("/consent/revoke", headers={"Origin": "http://localhost:3000"}).status_code == 200
    assert client.get("/cases", headers={"Host": "golpe.exemplo"}).status_code == 400
