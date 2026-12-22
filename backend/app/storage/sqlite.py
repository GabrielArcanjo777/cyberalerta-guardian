from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from typing import Any

SEEN_MESSAGE_DAYS = 7

_SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    case_id TEXT PRIMARY KEY,
    is_test INTEGER NOT NULL,
    updated_at TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS seen_messages (
    message_id TEXT PRIMARY KEY,
    seen_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SQLiteConnection:
    def __init__(self, path: str) -> None:
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
            self._conn.commit()
            return rows

    def script(self, sql: str) -> None:
        with self._lock:
            self._conn.executescript(sql)
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()


class Storage:
    """Casos, mensagens já vistas e configurações, em JSON dentro do SQLite."""

    def __init__(self, connection: SQLiteConnection | None = None) -> None:
        self._db = connection or SQLiteConnection(":memory:")
        self._db.script(_SCHEMA)

    # --- casos ---
    def save_case(self, case_id: str, *, is_test: bool, updated_at: str, payload: str) -> None:
        self._db.execute(
            "INSERT INTO cases(case_id, is_test, updated_at, payload) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(case_id) DO UPDATE SET updated_at=excluded.updated_at, payload=excluded.payload",
            (case_id, int(is_test), updated_at, payload),
        )

    def get_case(self, case_id: str) -> str | None:
        rows = self._db.execute("SELECT payload FROM cases WHERE case_id = ?", (case_id,))
        return rows[0]["payload"] if rows else None

    def list_cases(self) -> list[str]:
        return [row["payload"] for row in self._db.execute("SELECT payload FROM cases")]

    def delete_test_cases(self) -> None:
        self._db.execute("DELETE FROM cases WHERE is_test = 1")

    # --- mensagens repetidas ---
    def register_message(self, message_id: str) -> bool:
        """True na primeira vez. O WhatsApp reenvia a mesma mensagem quando a conexão cai."""
        limit = (_now() - timedelta(days=SEEN_MESSAGE_DAYS)).isoformat()
        self._db.execute("DELETE FROM seen_messages WHERE seen_at < ?", (limit,))
        return bool(
            self._db.execute(
                "INSERT OR IGNORE INTO seen_messages(message_id, seen_at) VALUES (?, ?) RETURNING message_id",
                (message_id, _now().isoformat()),
            )
        )

    def forget_message(self, message_id: str) -> None:
        self._db.execute("DELETE FROM seen_messages WHERE message_id = ?", (message_id,))

    # --- configurações ---
    def get(self, key: str) -> str | None:
        rows = self._db.execute("SELECT value FROM app_settings WHERE key = ?", (key,))
        return rows[0]["value"] if rows else None

    def put(self, key: str, value: str) -> None:
        self._db.execute(
            "INSERT INTO app_settings(key, value, updated_at) VALUES (?, ?, ?)"
            " ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, value, _now().isoformat()),
        )
