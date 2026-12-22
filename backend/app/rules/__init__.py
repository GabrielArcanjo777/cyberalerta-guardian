"""Motor de regras: lê regras/regras.json, o mesmo arquivo que vai dentro do app Android.

conferencia/conferencia.jsonl guarda mensagens de teste com a pontuação esperada. Os testes
daqui e os do Android leem esse arquivo, então os dois lados não podem divergir.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

_DATA = json.loads((Path(__file__).parent / "regras" / "regras.json").read_text(encoding="utf-8"))

CASE_THRESHOLD: int = _DATA["casoAPartirDe"]
ALERT_THRESHOLD: int = _DATA["alertaAPartirDe"]


@dataclass(frozen=True)
class Rule:
    id: str
    label: str
    weight: int
    advice: str | None
    patterns: tuple[re.Pattern[str], ...]


RULES = tuple(
    Rule(
        id=item["id"],
        label=item["nome"],
        weight=item["peso"],
        advice=item.get("conselho"),
        patterns=tuple(re.compile(pattern) for pattern in item["padroes"]),
    )
    for item in _DATA["regras"]
)


@dataclass(frozen=True)
class Analysis:
    score: int
    level: str
    rules: tuple[Rule, ...]

    @property
    def opens_case(self) -> bool:
        return self.score >= CASE_THRESHOLD

    @property
    def alerts(self) -> bool:
        return self.score >= ALERT_THRESHOLD

    @property
    def steps(self) -> list[str]:
        if not self.opens_case:
            return list(_DATA["conselhos"]["baixo"])
        return [*_DATA["conselhos"]["risco"], *(rule.advice for rule in self.rules if rule.advice)]

    @property
    def if_already_happened(self) -> list[str]:
        return list(_DATA["conselhos"]["jaAconteceu"])


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).lower()


def analyze(text: str) -> Analysis:
    normalized = _normalize(text)
    matched = tuple(rule for rule in RULES if any(pattern.search(normalized) for pattern in rule.patterns))
    score = min(100, sum(rule.weight for rule in matched))
    level = "high" if score >= ALERT_THRESHOLD else "medium" if score >= CASE_THRESHOLD else "low"
    return Analysis(score=score, level=level, rules=matched)
