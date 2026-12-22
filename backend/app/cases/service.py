from __future__ import annotations

from collections import Counter
from threading import Lock

from app.cases.models import (
    Alert,
    Case,
    CaseList,
    CaseStatus,
    HistoryEntry,
    Signal,
    SignalCount,
    Summary,
    utc_now,
)
from app.rules import Analysis
from app.storage import Storage, storage

_DECISIONS = {
    CaseStatus.OPEN: "Caso reaberto.",
    CaseStatus.CONFIRMED_SCAM: "Marcado como golpe.",
    CaseStatus.FALSE_ALARM: "Marcado como alarme falso.",
}


class CaseNotFoundError(LookupError):
    pass


class CaseService:
    def __init__(self, store: Storage = storage) -> None:
        self._store = store
        self._lock = Lock()

    def open(
        self,
        analysis: Analysis,
        *,
        message: str | None,
        protected_person_alias: str,
        guardian_alias: str,
        is_test: bool = False,
    ) -> Case:
        case = Case(
            is_test=is_test,
            protected_person_alias=protected_person_alias,
            guardian_alias=guardian_alias,
            message=message,
            marks=analysis.marks if message else [],
            score=analysis.score,
            level=analysis.level,
            signals=[Signal(id=rule.id, label=rule.label, weight=rule.weight) for rule in analysis.rules],
            steps=analysis.steps,
            history=[HistoryEntry(text=f"Mensagem recebida: {analysis.score} pontos.")],
        )
        return self._save(case)

    def add_alert(self, case: Case, alert: Alert) -> Case:
        text = {
            "sent": f"Aviso enviado para {case.guardian_alias}.",
            "simulated": f"Aviso para {case.guardian_alias} simulado. Nada saiu daqui.",
            "failed": f"O aviso para {case.guardian_alias} falhou.",
        }[alert.status]
        # Relê o caso: a família pode ter decidido enquanto o aviso saía.
        with self._lock:
            case = self.get(case.case_id)
            history = [*case.history, HistoryEntry(text=text)]
            return self._save(case.model_copy(update={"alert": alert, "history": history}))

    def set_alert(self, case: Case, alert: Alert) -> None:
        with self._lock:
            self._save(self.get(case.case_id).model_copy(update={"alert": alert}))

    def decide(self, case_id: str, status: CaseStatus) -> Case:
        with self._lock:
            case = self.get(case_id)
            if case.status == status:
                return case
            history = [*case.history, HistoryEntry(text=_DECISIONS[status])]
            return self._save(case.model_copy(update={"status": status, "history": history, "updated_at": utc_now()}))

    def get(self, case_id: str) -> Case:
        payload = self._store.get_case(case_id)
        if payload is None:
            raise CaseNotFoundError(case_id)
        return Case.model_validate_json(payload)

    def list(self) -> CaseList:
        cases = [Case.model_validate_json(payload) for payload in self._store.list_cases()]
        cases.sort(key=lambda case: case.created_at, reverse=True)
        signals = Counter(signal.label for case in cases for signal in case.signals)
        return CaseList(
            summary=Summary(
                total=len(cases),
                open=sum(case.status == CaseStatus.OPEN for case in cases),
                high=sum(case.level == "high" for case in cases),
                confirmed_scam=sum(case.status == CaseStatus.CONFIRMED_SCAM for case in cases),
                false_alarm=sum(case.status == CaseStatus.FALSE_ALARM for case in cases),
                test=sum(case.is_test for case in cases),
                by_signal=[SignalCount(label=label, cases=count) for label, count in signals.most_common()],
            ),
            cases=cases,
        )

    def delete_test_cases(self) -> None:
        self._store.delete_test_cases()

    def _save(self, case: Case) -> Case:
        self._store.save_case(
            case.case_id,
            is_test=case.is_test,
            updated_at=case.updated_at.isoformat(),
            payload=case.model_dump_json(),
        )
        return case
