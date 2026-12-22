# 003 — A home promete mais do que o detector faz

**Estado:** entregue em 2026-12-22 · **Aberta em:** 2026-12-22 · **Origem:** auditoria da branch `melhorias-auditoria`

Os três cenários do hero da home (`frontend/components/HeroSection.tsx`) dizem o que o sistema faz com cada mensagem. Medido com o motor real do webhook (`RiskAssessmentService`), só um deles é verdade.

- Especificação: [`especificacao.md`](especificacao.md)

## Entrega

Decisão: mudar as regras e unir os dois motores (ADR-012). Testes em `backend/app/tests/test_home_cumpre_o_que_promete.py`; métricas em `docs/metrics_v1.md` (alerta de 16 para 20 em 150, zero alarme falso).
