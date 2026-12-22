from pathlib import Path

import pytest

from app.storage.config import _resolve_sqlite_url

RAIZ = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("url", ["sqlite:///./guardian.db", "sqlite:///guardian.db", "guardian.db"])
def test_caminho_relativo_fica_na_pasta_do_projeto(url):
    # Fora do Windows isto ia para a raiz do disco: /guardian.db
    assert Path(_resolve_sqlite_url(url)) == RAIZ / "guardian.db"


def test_caminho_absoluto_e_respeitado(tmp_path):
    destino = tmp_path / "guardian.db"
    assert Path(_resolve_sqlite_url(f"sqlite:///{destino.as_posix()}")) == destino


def test_memoria_continua_em_memoria():
    assert _resolve_sqlite_url("sqlite:///:memory:") == ":memory:"
