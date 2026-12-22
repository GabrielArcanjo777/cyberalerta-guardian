from __future__ import annotations

import getpass
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.auth.crypto import hash_password, validate_password_strength  # noqa: E402
from app.auth.models import UserRole  # noqa: E402
from app.auth.repository import get_auth_repository  # noqa: E402
from app.auth.service import AuthService  # noqa: E402
from app.core.config import config  # noqa: E402


def _prompt(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip()
    return value or (default or "")


def _password_from_env() -> str | None:
    if not config.is_development:
        return None
    return os.getenv("INITIAL_ADMIN_PASSWORD")


def main() -> int:
    if config.storage_backend != "sqlite":
        # Em memória a conta sumiria quando este script terminasse, sem chegar na API.
        print("Nada foi criado: a conta precisa do SQLite para chegar na API.")
        print("Use 'python iniciar.py --admin' na raiz do projeto, ou STORAGE_BACKEND=sqlite nos dois processos.")
        return 1

    repository = get_auth_repository()
    service = AuthService(repository)

    email = os.getenv("INITIAL_ADMIN_EMAIL") if config.is_development else None
    name = os.getenv("INITIAL_ADMIN_NAME") if config.is_development else None
    password = _password_from_env()

    email = (email or _prompt("Email do admin")).strip().lower()
    name = (name or _prompt("Nome do admin", "CyberAlerta Admin")).strip()

    existing = repository.get_user_by_email(email)
    if existing:
        print("Já existe uma conta com esse email.")
        confirmation = input("Digite TROCAR para mudar a senha e virar admin, ou Enter para deixar como está: ").strip()
        if confirmation != "TROCAR":
            print("Nada mudou.")
            return 1

    if not password:
        password = getpass.getpass("Senha: ")
        confirm = getpass.getpass("Repita a senha: ")
        if password != confirm:
            print("As senhas são diferentes.")
            return 1

    errors = validate_password_strength(password)
    if errors:
        print("Senha fraca:")
        for error in errors:
            print(f"- {error}")
        return 1

    if existing:
        updated = existing.model_copy(
            update={
                "password_hash": hash_password(password),
                "full_name": name,
                "role": UserRole.ADMIN,
                "is_admin": True,
                "is_active": True,
            }
        )
        repository.update_user(updated)
        print("Conta de admin atualizada.")
        return 0

    service.create_user(email=email, full_name=name, password=password, role=UserRole.ADMIN, is_admin=True)
    print("Conta de admin criada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
