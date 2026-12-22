"""Pareamento por QR code na Evolution API 2.3: cria a instância, liga o webhook e busca o QR."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import httpx
from pydantic import BaseModel

from app.core.config import config as app_config
from app.core.logging import get_logger
from app.whatsapp.channel import WhatsAppConfig

logger = get_logger("pairing")

TIMEOUT_SECONDS = 15


class Connection(BaseModel):
    configured: bool = True
    state: str  # not_configured | unreachable | close | connecting | open
    qr_base64: str | None = None

    @property
    def is_open(self) -> bool:
        return self.state == "open"


class Pairing:
    def __init__(self, config: WhatsAppConfig | None = None, transport: httpx.BaseTransport | None = None) -> None:
        self._config = config or WhatsAppConfig.from_env()
        self._transport = transport
        self._webhook_ready = False

    def state(self) -> Connection:
        if not self._config.configured:
            return Connection(configured=False, state="not_configured")
        response = self._call("GET", "/instance/connectionState/{name}")
        if response is None:
            return Connection(state="unreachable")
        if response.status_code == 404:  # ainda não existe: nasce quando pedirem o QR
            return Connection(state="close")
        if response.is_error:
            return Connection(state="unreachable")
        instance = _json(response).get("instance") or {}
        return Connection(state=str(instance.get("state") or "close").lower())

    def qr(self) -> Connection:
        current = self.state()
        if current.state in ("not_configured", "unreachable"):
            return current
        self._prepare()
        if current.is_open:
            return current
        response = self._call("GET", "/instance/connect/{name}")
        if response is None or response.is_error:
            return Connection(state="unreachable")
        return Connection(state="connecting", qr_base64=_json(response).get("base64"))

    def reconnect(self) -> Connection:
        if not self._config.configured:
            return self.state()
        self._webhook_ready = False
        self._call("POST", "/instance/restart/{name}")
        return self.qr()

    def _prepare(self) -> None:
        """Garante que a instância existe e entrega as mensagens no nosso webhook."""
        if self._webhook_ready:
            return
        webhook = {
            "enabled": True,
            "url": app_config.evolution_webhook_url,
            "byEvents": False,
            "base64": False,
            "events": ["MESSAGES_UPSERT"],
        }
        if app_config.evolution_webhook_secret:
            webhook["headers"] = {"X-Evolution-Webhook-Secret": app_config.evolution_webhook_secret}
        response = self._call("POST", "/webhook/set/{name}", {"webhook": webhook})
        if response is not None and response.status_code == 404:
            response = self._call(
                "POST",
                "/instance/create",
                {
                    "instanceName": self._config.instance_name,
                    "integration": "WHATSAPP-BAILEYS",
                    "qrcode": True,
                    "webhook": webhook,
                },
            )
        self._webhook_ready = response is not None and response.is_success

    def _call(self, method: str, path: str, body: Mapping[str, Any] | None = None) -> httpx.Response | None:
        try:
            with httpx.Client(
                base_url=str(self._config.api_url).rstrip("/"),
                headers={"apikey": str(self._config.api_key)},
                timeout=TIMEOUT_SECONDS,
                transport=self._transport,
            ) as client:
                return client.request(method, path.format(name=self._config.instance_name), json=body)
        except httpx.HTTPError as exc:
            logger.warning("Evolution API não respondeu: %s", exc.__class__.__name__)
            return None


def _json(response: httpx.Response) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}
