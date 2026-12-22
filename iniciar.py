"""Prepara e liga o Guardian inteiro com um comando.

    python iniciar.py            instala o que falta, liga a API e o painel e abre o navegador
    python iniciar.py --admin    cria a conta de administrador antes de ligar
    python iniciar.py --sem-abrir
    python iniciar.py --host 0.0.0.0    deixa o Docker do Linux alcançar a API

Os dados ficam em cyberalerta_guardian.db, nesta pasta. Se existir um .env, ele vale mais
que os padrões daqui. O envio real de mensagem vem desligado e só se liga no painel.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
BACKEND = RAIZ / "backend"
FRONTEND = RAIZ / "frontend"
VENV = BACKEND / ".venv"
WINDOWS = os.name == "nt"
PYTHON = VENV / ("Scripts/python.exe" if WINDOWS else "bin/python")
API = "http://localhost:8000"
PAINEL = "http://localhost:3000"


def parar(mensagem: str) -> None:
    raise SystemExit(f"\n{mensagem}")


def rodar(comando: list[str], pasta: Path) -> None:
    if subprocess.run(comando, cwd=pasta, check=False).returncode != 0:
        parar(f"Não deu certo: {' '.join(map(str, comando))}\nVeja o erro acima e rode de novo.")


def mudou(arquivo: Path, marca: Path) -> bool:
    """Compara com a última instalação, para não reinstalar tudo a cada vez."""
    return not marca.exists() or marca.read_text() != hashlib.sha256(arquivo.read_bytes()).hexdigest()


def anotar(arquivo: Path, marca: Path) -> None:
    marca.write_text(hashlib.sha256(arquivo.read_bytes()).hexdigest())


def preparar(npm: str) -> None:
    if not PYTHON.exists():
        print("Criando o ambiente do Python...")
        rodar([sys.executable, "-m", "venv", str(VENV)], BACKEND)
    requisitos, marca = BACKEND / "requirements.txt", VENV / ".instalado"
    if mudou(requisitos, marca):
        print("Instalando o backend...")
        rodar([str(PYTHON), "-m", "pip", "install", "-q", "-r", str(requisitos)], BACKEND)
        anotar(requisitos, marca)
    trava, marca = FRONTEND / "package-lock.json", FRONTEND / "node_modules" / ".instalado"
    if mudou(trava, marca):
        print("Instalando o painel (na primeira vez demora alguns minutos)...")
        rodar([npm, "ci", "--no-audit", "--no-fund"], FRONTEND)
        anotar(trava, marca)


def porta_livre(porta: int) -> bool:
    with socket.socket() as conexao:
        conexao.settimeout(0.5)
        return conexao.connect_ex(("127.0.0.1", porta)) != 0


def ligar(comando: list[str], pasta: Path, ambiente: dict[str, str]) -> subprocess.Popen:
    return subprocess.Popen(comando, cwd=pasta, env=ambiente, start_new_session=not WINDOWS)


def desligar(processo: subprocess.Popen) -> None:
    if processo.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(processo.pid)], capture_output=True, check=False)
    else:
        os.killpg(processo.pid, signal.SIGTERM)
    processo.wait(timeout=15)


def esperar(url: str, processo: subprocess.Popen, nome: str) -> None:
    limite = time.monotonic() + 120
    while time.monotonic() < limite:
        if processo.poll() is not None:
            parar(f"{nome} parou antes de ficar pronto. O motivo está acima.")
        try:
            with urllib.request.urlopen(url, timeout=3):
                return
        except OSError:
            time.sleep(0.5)
    parar(f"{nome} não respondeu em 2 minutos.")


def main() -> int:
    opcoes = argparse.ArgumentParser(description="Liga o CyberAlerta Guardian.")
    opcoes.add_argument("--admin", action="store_true", help="cria a conta de administrador antes de ligar")
    opcoes.add_argument("--sem-abrir", action="store_true", help="não abre o navegador")
    opcoes.add_argument("--host", default="127.0.0.1", help="endereço em que a API escuta")
    args = opcoes.parse_args()

    if sys.version_info < (3, 11):
        parar("Precisa do Python 3.11 ou mais novo.")
    npm = shutil.which("npm")
    if not npm:
        parar("Não achei o npm. Instale o Node.js 22 em https://nodejs.org e rode de novo.")
    for porta in (8000, 3000):
        if not porta_livre(porta):
            parar(f"A porta {porta} já está em uso. Feche o programa que está nela e rode de novo.")

    preparar(npm)
    ambiente = {"STORAGE_BACKEND": "sqlite", **os.environ}
    if args.admin:
        subprocess.run([str(PYTHON), str(RAIZ / "scripts" / "create_admin.py")], cwd=BACKEND, env=ambiente, check=False)

    for sinal in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sinal, signal.default_int_handler)
    processos: list[subprocess.Popen] = []
    try:
        api = ligar([str(PYTHON), "-m", "uvicorn", "main:app", "--host", args.host, "--port", "8000", "--log-level", "warning"], BACKEND, ambiente)
        processos.append(api)
        esperar(f"{API}/health", api, "A API")
        painel = ligar([npm, "run", "dev"], FRONTEND, ambiente)
        processos.append(painel)
        esperar(PAINEL, painel, "O painel")

        print(f"\nGuardian ligado em {PAINEL}")
        print("  1. Crie sua conta. Ela fica só neste computador.")
        print("  2. Clique em Carregar casos de teste.")
        print("Ctrl+C desliga tudo.\n")
        if not args.sem_abrir:
            webbrowser.open(PAINEL)
        while all(processo.poll() is None for processo in processos):
            time.sleep(1)
        parar("A API ou o painel parou. O motivo está acima.")
    except KeyboardInterrupt:
        print("\nDesligando...")
    finally:
        for processo in reversed(processos):
            desligar(processo)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
