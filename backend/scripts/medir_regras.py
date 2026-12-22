"""Mede as regras nas 305 mensagens sintéticas e reescreve docs/metricas.md.

Uso, dentro de backend/:  python scripts/medir_regras.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "backend"))

from app.rules import ALERT_THRESHOLD, CASE_THRESHOLD, analyze


def main() -> int:
    linhas = (RAIZ / "backend/app/rules/conferencia/conferencia.jsonl").read_text(encoding="utf-8").splitlines()
    itens = [item for item in map(json.loads, linhas) if item["golpe"] is not None]
    golpes = [item for item in itens if item["golpe"]]
    comuns = [item for item in itens if not item["golpe"]]

    def acima(grupo: list[dict], limite: int) -> list[dict]:
        return [item for item in grupo if analyze(item["texto"]).score >= limite]

    falsos = acima(comuns, CASE_THRESHOLD)
    texto = f"""# Quanto as regras acertam

Arquivo gerado por `backend/scripts/medir_regras.py`. São {len(itens)} mensagens **inventadas** ({len(golpes)} de golpe, {len(comuns)} comuns), escritas com ajuda de IA. Não valem como medida de mundo real.

| | Golpes pegos | Alarme falso |
|---|---|---|
| Vira caso ({CASE_THRESHOLD} pontos ou mais) | {len(acima(golpes, CASE_THRESHOLD))} de {len(golpes)} | {len(falsos)} de {len(comuns)} |
| Avisa o contato ({ALERT_THRESHOLD} pontos ou mais) | {len(acima(golpes, ALERT_THRESHOLD))} de {len(golpes)} | {len(acima(comuns, ALERT_THRESHOLD))} de {len(comuns)} |

O limite do aviso é alto de propósito: se a família recebe alarme falso, para de ler.

## Mensagens comuns que viraram caso

"""
    texto += "\n".join(f"- {analyze(item['texto']).score} pontos: {item['texto']}" for item in falsos) + "\n"
    (RAIZ / "docs" / "metricas.md").write_text(texto, encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
