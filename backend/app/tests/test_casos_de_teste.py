"""Os casos fictícios passam pelas mesmas regras e nunca chegam à rede."""
import dataclasses

import pytest
from fastapi.testclient import TestClient

import main
from app import api
from app.rules import analyze


@pytest.fixture
def client():
    cliente = TestClient(main.app)
    yield cliente
    cliente.delete("/cases/test")


def test_carregar_duas_vezes_nao_duplica(client):
    primeira = client.post("/cases/test").json()["summary"]
    segunda = client.post("/cases/test").json()["summary"]
    assert primeira == segunda
    assert segunda["test"] == len(api._TEST_CASES) == 7


def test_pontos_vem_do_motor_e_o_resumo_bate_com_a_lista(client):
    corpo = client.post("/cases/test").json()
    casos = [c for c in corpo["cases"] if c["is_test"]]
    assert casos[0]["message"] == api._TEST_CASES[0]["mensagem"]
    for caso in casos:
        assert caso["score"] == analyze(caso["message"]).score
        assert (caso["alert"] is not None) == (caso["level"] == "high")
    resumo = corpo["summary"]
    assert resumo["open"] + resumo["confirmed_scam"] + resumo["false_alarm"] == resumo["total"] == len(corpo["cases"])
    for sinal in resumo["by_signal"]:
        assert sinal["cases"] == sum(sinal["label"] in [s["label"] for s in c["signals"]] for c in corpo["cases"])


def test_nao_envia_nem_com_o_envio_real_ligado(client, monkeypatch):
    class Proibido:
        def send_text(self, **_):
            raise AssertionError("caso de teste tentou enviar")

    monkeypatch.setattr(api.guardian.sender, "_transport", Proibido())
    monkeypatch.setattr(
        api.guardian.sender,
        "config",
        dataclasses.replace(
            api.guardian.sender.config, api_url="http://x", api_key="k", instance_name="i",
            trusted_contact="5511888882222", dry_run=False, real_send_enabled=True,
            allowed_recipients=("5511888882222",),
        ),
    )
    for caso in client.post("/cases/test").json()["cases"]:
        assert caso["alert"] is None or caso["alert"]["status"] == "simulated"


def test_apagar_remove_so_os_de_teste(client):
    real = api.guardian.cases.open(
        analyze("Troquei de número, faz um Pix urgente"), message=None,
        protected_person_alias="Dona Lúcia", guardian_alias="Gabriel",
    )
    client.post("/cases/test")
    restantes = client.delete("/cases/test").json()["cases"]
    assert real.case_id in {c["case_id"] for c in restantes}
    assert not any(c["is_test"] for c in restantes)
