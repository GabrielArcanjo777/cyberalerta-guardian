from __future__ import annotations

from datetime import datetime, timezone

from app.consent.models import Consent, ConsentAcceptRequest, ConsentEvent, ConsentStatus
from app.storage import Storage, storage

_KEY = "consent"


class ConsentService:
    """Uma pessoa protegida por instalação. Sem opt-in ativo, nada é analisado."""

    def __init__(self, store: Storage = storage) -> None:
        self._store = store

    def get(self) -> Consent:
        saved = self._store.get(_KEY)
        return Consent.model_validate_json(saved) if saved else Consent()

    def active(self) -> Consent | None:
        consent = self.get()
        return consent if consent.status == ConsentStatus.ACTIVE else None

    def accept(self, request: ConsentAcceptRequest) -> Consent:
        return self._save(
            self.get().model_copy(update={**request.model_dump()}),
            ConsentStatus.ACTIVE,
        )

    def revoke(self) -> Consent:
        return self._save(self.get(), ConsentStatus.REVOKED)

    def _save(self, consent: Consent, status: ConsentStatus) -> Consent:
        event = ConsentEvent(status=status, at=datetime.now(timezone.utc))
        saved = consent.model_copy(update={"status": status, "events": [*consent.events, event]})
        self._store.put(_KEY, saved.model_dump_json())
        return saved
