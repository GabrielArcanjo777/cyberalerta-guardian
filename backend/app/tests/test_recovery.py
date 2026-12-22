from fastapi.testclient import TestClient
from main import app


def test_recovery_paid_true_returns_checklist():
    client = TestClient(app)
    payload = {
        "paid": True,
        "clicked_link": False,
        "shared_documents": False,
        "shared_password": False,
        "installed_app": False,
        "shared_sms_code": False,
    }
    response = client.post("/recovery", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "Contactar instituição financeira imediatamente." in data["checklist"]
    assert "Registrar ocorrência de fraude e bloquear transação." in data["checklist"]
