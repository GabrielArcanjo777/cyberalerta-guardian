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
    # Trechos que dispararam as regras, em posições de texto do JavaScript (UTF-16).
    marks: list[tuple[int, int]]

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


_INVISIBLE = {"Mn", "Mc", "Me", "Cf"}  # acentos e caracteres de largura zero


def _normalize(text: str) -> tuple[str, list[tuple[int, int]]]:
    """Minúsculas, sem acento e só ASCII, com a posição de cada letra no texto original.

    O que sobra fora do ASCII vira espaço: as classes de letra das regex mudam de sentido entre Python, JavaScript e
    Android quando há letra de outro alfabeto.
    """
    letters: list[str] = []
    origin: list[tuple[int, int]] = []
    position = 0
    for char in text:
        size = len(char.encode("utf-16-le")) // 2
        plain = "".join(
            c if " " <= c < "\x7f" else " "
            for c in unicodedata.normalize("NFKD", char).lower()
            if unicodedata.category(c) not in _INVISIBLE
        )
        letters.append(plain)
        origin += [(position, position + size)] * len(plain)
        position += size
    return "".join(letters), origin


def _merge(ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[tuple[int, int]] = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def analyze(text: str) -> Analysis:
    normalized, origin = _normalize(text)
    matched: list[Rule] = []
    marks: list[tuple[int, int]] = []
    for rule in RULES:
        hits = [hit for pattern in rule.patterns for hit in pattern.finditer(normalized)]
        if hits:
            matched.append(rule)
            marks += [(origin[hit.start()][0], origin[hit.end() - 1][1]) for hit in hits]
    score = min(100, sum(rule.weight for rule in matched))
    level = "high" if score >= ALERT_THRESHOLD else "medium" if score >= CASE_THRESHOLD else "low"
    return Analysis(score=score, level=level, rules=tuple(matched), marks=_merge(marks))
