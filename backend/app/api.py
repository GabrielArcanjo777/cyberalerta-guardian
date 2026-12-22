"""Rotas do painel, da análise e do webhook. Login e MFA ficam em app/auth."""
from __future__ import annotations

import dataclasses
import json
import logging
import re
from pathlib import Path
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, StrictBool

from app.auth import require_sensitive_access
from app.cases.models import CaseList, DecisionRequest
from app.cases import Case, CaseNotFoundError, CaseStatus
from app.consent import Consent, ConsentAcceptRequest
from app.core.config import config
from app.core.logging import get_logger, structured_log
from app.core.security import check_rate_limit, same_secret, validate_message_text
from app.rules import analyze
from app.storage import storage
from app.whatsapp.channel import InvalidPayload
from app.whatsapp.pairing import Connection, Pairing
from app.whatsapp.service import GuardianService, WebhookResult

logger = get_logger("api")
guardian = GuardianService()
pairing = Pairing()
_TEST_CASES = json.loads((Path(__file__).parent / "cases" / "casos_teste.json").read_text(encoding="utf-8"))

public = APIRouter()
private = APIRouter(dependencies=[Depends(require_sensitive_access)])


# --- análise ---
class AnalyzeRequest(BaseModel):
    message: str


class AnalyzedSignal(BaseModel):
    id: str
    label: str
    weight: int


class AnalyzeResponse(BaseModel):
    score: int
    level: str
    signals: list[AnalyzedSignal]
    marks: list[tuple[int, int]]
    steps: list[str]
    if_already_happened: list[str]


@public.post("/analyze", response_model=AnalyzeResponse)
def analyze_message(request: Request, payload: AnalyzeRequest):
    check_rate_limit(request, bucket="analyze")
    result = analyze(validate_message_text(payload.message))
    return AnalyzeResponse(
        score=result.score,
        level=result.level,
        signals=[AnalyzedSignal(id=rule.id, label=rule.label, weight=rule.weight) for rule in result.rules],
        marks=result.marks,
        steps=result.steps,
        if_already_happened=result.if_already_happened,
    )


# --- casos ---
@private.get("/cases", response_model=CaseList)
def list_cases():
    return guardian.cases.list()


_test_cases_lock = Lock()


@private.post("/cases/test", response_model=CaseList)
def load_test_cases():
    with _test_cases_lock:
        guardian.cases.delete_test_cases()
        for item in reversed(_TEST_CASES):  # o primeiro do arquivo aparece no topo
            case = guardian.add_test_case(item["mensagem"], person=item["pessoa"], guardian=item["contato"])
            if case and "decisao" in item:
                guardian.cases.decide(case.case_id, CaseStatus(item["decisao"]))
        return guardian.cases.list()


@private.delete("/cases/test", response_model=CaseList)
def remove_test_cases():
    guardian.cases.delete_test_cases()
    return guardian.cases.list()


@private.post("/cases/{case_id}/decision", response_model=Case)
def decide_case(case_id: str, payload: DecisionRequest):
    try:
        return guardian.cases.decide(case_id, payload.status)
    except CaseNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Caso não encontrado.") from exc


# --- consentimento ---
@private.get("/consent", response_model=Consent)
def get_consent():
    return guardian.consent.get()


@private.post("/consent/accept", response_model=Consent)
def accept_consent(payload: ConsentAcceptRequest):
    return guardian.consent.accept(payload)


@private.post("/consent/revoke", response_model=Consent)
def revoke_consent():
    return guardian.consent.revoke()


# --- WhatsApp ---
@private.get("/whatsapp/status", response_model=Connection)
def whatsapp_status():
    return pairing.state()


@private.get("/whatsapp/qr", response_model=Connection)
def whatsapp_qr():
    return pairing.qr()


@private.post("/whatsapp/reconnect", response_model=Connection)
def whatsapp_reconnect():
    return pairing.reconnect()


def _check_webhook_secret(request: Request) -> None:
    if not config.evolution_webhook_secret:
        if config.is_development:
            return
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Server configuration error")
    header = request.headers.get("X-Evolution-Webhook-Secret")
    if not header or not same_secret(header, config.evolution_webhook_secret):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Forbidden")


_MAX_WEBHOOK_BYTES = 1_000_000


async def _webhook_payload(request: Request) -> dict:
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > _MAX_WEBHOOK_BYTES:
            raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, detail="Corpo grande demais.")
    try:
        payload = json.loads(body or b"{}")
    except (ValueError, RecursionError) as exc:
        raise HTTPException(status_code=422, detail="JSON inválido.") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="O corpo precisa ser um objeto JSON.")
    return payload


@public.post("/webhook/evolution", response_model=WebhookResult)
async def evolution_webhook(request: Request):
    # A senha é conferida antes de ler o corpo, que não é confiável.
    _check_webhook_secret(request)
    check_rate_limit(request, bucket="evolution_webhook")
    payload = await _webhook_payload(request)
    try:
        # O envio do aviso espera a rede; fora da thread principal ele não trava as outras rotas.
        return await run_in_threadpool(guardian.handle_webhook, payload)
    except InvalidPayload as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# --- configurações ---
def _phone(value: str) -> str:
    """Deixa no formato +55 21 99999 0000 sem espaços. Sem o código do país, assume Brasil."""
    value = value.strip()
    if not value:
        return ""
    number = re.sub(r"[^0-9]", "", value)
    if not value.startswith("+") and len(number) in (10, 11):
        number = "55" + number
    if not re.fullmatch(r"[+0-9 ().-]+", value) or not 11 <= len(number) <= 15:
        raise HTTPException(status_code=422, detail="Número inválido. Use +55, o DDD e o número.")
    return "+" + number


class Settings(BaseModel):
    trusted_contact: str
    dry_run: bool
    beta_real_send_enabled: bool


class SettingsUpdate(BaseModel):
    trusted_contact: str | None = None
    dry_run: StrictBool | None = None
    beta_real_send_enabled: StrictBool | None = None


def _real_send_problem() -> str | None:
    """O que falta no .env para o envio real poder existir. Vale na hora do envio, não só no botão."""
    if config.real_send_locked:
        return "O .env mantém o envio desligado. Tire DRY_RUN=true e BETA_REAL_SEND_ENABLED=false de lá."
    # Sem login, qualquer um na rede trocaria o destino. Sem a senha do webhook, forjaria um golpe.
    if not config.auth_require_sensitive_routes or not config.evolution_webhook_secret:
        return "Para ligar o envio real, defina AUTH_REQUIRE_SENSITIVE_ROUTES=true e EVOLUTION_WEBHOOK_SECRET no .env."
    return None


def _apply_send_gate() -> None:
    """A lista de destinos liberados é sempre um número só: o contato de confiança."""
    allowed = _real_send_problem() is None
    guardian.sender.config = dataclasses.replace(
        guardian.sender.config,
        trusted_contact=config.trusted_contact or None,
        dry_run=config.dry_run or not allowed,
        real_send_enabled=config.beta_real_send_enabled and allowed,
        allowed_recipients=(config.trusted_contact,) if config.trusted_contact else (),
    )


def load_saved_settings() -> None:
    """O que foi salvo no painel vale mais que o .env, menos para ligar o envio."""
    saved_contact = storage.get("trusted_contact")
    if saved_contact is not None:
        config.trusted_contact = saved_contact
    for key in ("dry_run", "beta_real_send_enabled"):
        saved = storage.get(key)
        if saved is not None:
            setattr(config, key, saved == "true")
    _apply_send_gate()


def _settings() -> Settings:
    # O que está valendo, e não o que foi pedido.
    sender = guardian.sender.config
    return Settings(
        trusted_contact=config.trusted_contact,
        dry_run=sender.dry_run,
        beta_real_send_enabled=sender.real_send_enabled,
    )


@private.get("/settings", response_model=Settings)
def get_settings():
    return _settings()


@private.put("/settings", response_model=Settings)
def update_settings(payload: SettingsUpdate):
    changes = payload.model_dump(exclude_none=True)
    if "trusted_contact" in changes:
        changes["trusted_contact"] = _phone(changes["trusted_contact"])
    if changes.get("beta_real_send_enabled") or changes.get("dry_run") is False:
        problem = _real_send_problem()
        if problem:
            structured_log(logger, "real_send_blocked", level=logging.WARNING, reason="env")
            raise HTTPException(status_code=403, detail=problem)
    for key, value in changes.items():
        setattr(config, key, value)
        storage.put(key, str(value).lower() if isinstance(value, bool) else value)
    _apply_send_gate()
    return _settings()


load_saved_settings()
