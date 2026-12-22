# 004 — Nome do remetente no alerta e webhook sem checar consentimento

**Estado:** entregue em 2026-12-22 · **Aberta em:** 2026-12-22 · **Origem:** auditoria da branch `melhorias-auditoria`

Toca PII, consentimento e o texto que vai ao contato de confiança. Pelo `AGENTS.md`, isso é decisão humana: o Gabriel pediu a correção em 22/12/2026.

- Especificação: [`especificacao.md`](especificacao.md)

## Entrega

Decisão: descartar sem consentimento, usar o apelido do cadastro e não guardar o `pushName` (ADR-011). Testes em `backend/app/tests/test_consentimento_no_webhook.py` e `frontend/e2e/consentimento.spec.ts`.
