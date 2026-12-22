"""Evolution API: lê o webhook e envia o aviso, sempre atrás da trava de envio.

Integração não oficial (WhatsApp Web). O número pode ser bloqueado pela Meta.
"""
from __future__ import annotations

import os
import time
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from app.core.security import readable

SEND_TIMEOUT_SECONDS = 10
# Uma rajada de golpes não pode virar uma rajada de avisos: irrita a família e bloqueia o número.
MAX_SENDS = 5
SENDS_WINDOW_SECONDS = 600


def _flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    return default if value is None else value.strip().lower() in ("1", "true", "yes", "on")


def digits(value: str) -> str:
    return "".join(char for char in value if char.isdigit())


def same_phone(a: str, b: str) -> bool:
    """O WhatsApp guarda números antigos do Brasil sem o 9 da frente."""
    def key(value: str) -> str:
        number = digits(value)
        return number[:4] + number[5:] if len(number) == 13 and number.startswith("55") else number
    return bool(digits(a)) and key(a) == key(b)


def mask_address(value: str) -> str:
    number = digits(value)
    return f"{'*' * max(len(number) - 4, 0)}{number[-4:]}" if number else ""


@dataclass(frozen=True)
class WhatsAppConfig:
    api_url: str | None = None
    api_key: str | None = None
    instance_name: str | None = None
    trusted_contact: str | None = None
    # Trava de envio real: só sai mensagem com as três condições liberadas.
    dry_run: bool = True
    real_send_enabled: bool = False
    allowed_recipients: tuple[str, ...] = ()

    @classmethod
    def from_env(cls) -> WhatsAppConfig:
        return cls(
            api_url=os.getenv("EVOLUTION_API_URL") or None,
            api_key=os.getenv("EVOLUTION_API_KEY") or None,
            instance_name=os.getenv("EVOLUTION_INSTANCE_NAME") or None,
            trusted_contact=os.getenv("TRUSTED_CONTACT") or None,
            dry_run=_flag("DRY_RUN", True),
            real_send_enabled=_flag("BETA_REAL_SEND_ENABLED", False),
        )

    @property
    def configured(self) -> bool:
        return bool(self.api_url and self.api_key and self.instance_name)

    def blocked_reason(self, to_address: str) -> str | None:
        """Motivo para NÃO enviar de verdade, ou None se está liberado."""
        if self.dry_run:
            return "dry_run"
        if not self.real_send_enabled:
            return "real_send_disabled"
        if digits(to_address) not in {digits(item) for item in self.allowed_recipients if digits(item)}:
            return "recipient_not_allowed"
        return None


class InvalidPayload(ValueError):
    pass


@dataclass(frozen=True)
class InboundMessage:
    message_id: str
    text: str
    # Só para nunca responder a quem mandou. Não é gravado.
    senders: tuple[str, ...] = ()


def parse_webhook(payload: Mapping[str, Any]) -> InboundMessage | None:
    """Mensagem de texto recebida, ou None se o evento não interessa.

    O pushName não sai daqui: nada depois precisa dele.
    """
    event = str(payload.get("event") or "").strip().replace(".", "_").upper()
    if event and event != "MESSAGES_UPSERT":
        return None
    data = payload.get("data") or {}
    if isinstance(data, list):
        data = data[0] if data else {}
    if not isinstance(data, Mapping):
        raise InvalidPayload("O campo data precisa ser um objeto.")
    key = data.get("key") if isinstance(data.get("key"), Mapping) else {}
    if key.get("fromMe"):
        return None
    chat = str(key.get("remoteJid") or "")
    if chat.endswith(("@broadcast", "@newsletter")):  # status e canais não são conversa
        return None
    message = data.get("message") if isinstance(data.get("message"), Mapping) else {}
    text = _text(message)
    if not text:
        if message:  # áudio, figurinha, reação: não há texto para as regras
            return None
        raise InvalidPayload("Mensagem sem texto.")
    message_id = str(key.get("id") or data.get("id") or "")
    if not message_id:
        raise InvalidPayload("Mensagem sem id.")
    senders = (key.get(name) for name in ("remoteJid", "remoteJidAlt", "participant", "participantAlt"))
    return InboundMessage(
        message_id=readable(message_id),
        text=readable(text),
        senders=tuple(str(jid).split("@")[0].split(":")[0] for jid in senders if jid),
    )


_WRAPPERS = (
    "ephemeralMessage",
    "viewOnceMessage",
    "viewOnceMessageV2",
    "viewOnceMessageV2Extension",
    "documentWithCaptionMessage",
)


def _text(message: Mapping[str, Any]) -> str:
    # Mensagens temporárias e de visualização única vêm embrulhadas.
    for _ in range(5):
        inner = next((message[name] for name in _WRAPPERS if isinstance(message.get(name), Mapping)), None)
        if inner is None or not isinstance(inner.get("message"), Mapping):
            break
        message = inner["message"]
    if message.get("conversation"):
        return str(message["conversation"]).strip()
    for name, field in (
        ("extendedTextMessage", "text"),
        ("imageMessage", "caption"),
        ("videoMessage", "caption"),
        ("documentMessage", "caption"),
    ):
        part = message.get(name)
        if isinstance(part, Mapping) and part.get(field):
            return str(part[field]).strip()
    return ""


class Transport(Protocol):
    def send_text(self, *, config: WhatsAppConfig, to_address: str, body: str) -> None: ...


class HttpTransport:
    def send_text(self, *, config: WhatsAppConfig, to_address: str, body: str) -> None:
        response = httpx.post(
            f"{str(config.api_url).rstrip('/')}/message/sendText/{config.instance_name}",
            json={"number": digits(to_address), "text": body},
            headers={"apikey": str(config.api_key)},
            timeout=SEND_TIMEOUT_SECONDS,
        )
        response.raise_for_status()


@dataclass(frozen=True)
class SendResult:
    status: str  # sent | simulated | failed
    reason: str | None = None


class WhatsAppSender:
    def __init__(self, config: WhatsAppConfig | None = None, transport: Transport | None = None) -> None:
        self.config = config or WhatsAppConfig.from_env()
        self._transport = transport or HttpTransport()
        self._sends: deque[float] = deque(maxlen=MAX_SENDS)

    def send(self, to_address: str, body: str) -> SendResult:
        # A trava vem antes de tudo, inclusive de saber se a Evolution está configurada.
        blocked = self.config.blocked_reason(to_address)
        if blocked:
            return SendResult("simulated", blocked)
        if not self.config.configured:
            return SendResult("failed", "not_configured")
        now = time.monotonic()
        if len(self._sends) == MAX_SENDS and now - self._sends[0] < SENDS_WINDOW_SECONDS:
            return SendResult("failed", "too_many")
        self._sends.append(now)
        try:
            self._transport.send_text(config=self.config, to_address=to_address, body=body)
        except Exception as exc:  # rede fora, 4xx, 5xx: o caso continua no painel
            return SendResult("failed", exc.__class__.__name__)
        return SendResult("sent")
