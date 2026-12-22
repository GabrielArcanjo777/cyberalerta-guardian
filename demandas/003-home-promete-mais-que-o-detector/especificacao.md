# Especificação

## Problema

Mensagens do hero da home passadas pelo mesmo caminho do `/webhook/evolution` (DRY_RUN, em memória), em 22/dez/2026:

| Cenário na home | O que a home diz | Resultado real |
|---|---|---|
| Golpe do Pix — "Mãe, troquei de número. Preciso fazer um Pix urgente." | risco alto, alerta ao contato | `high 65`, caso + alerta ✅ |
| Falso banco — "Banco XYZ: seu cartão foi bloqueado. Envie o código do SMS para desbloquear." | risco alto, alerta ao contato | `low 35` (`password_or_code`), **sem caso, sem alerta** |
| Link falso — "Você ganhou um prêmio! Resgate aqui: bit.ly/xz9-premio" | registrar no console para revisão | era `low 0`; depois do commit da regra de encurtador, `low 20` — **ainda sem caso** |

Além disso há **dois motores de risco**: `/analyze` (usado em `/before-pix`) roda `app/agents/risk_scoring_agent.py`; o webhook roda `app/event_model/risk_assessment_service.py`. A mesma mensagem pode ter score diferente em cada tela.

## Objetivo

O que a home promete para cada exemplo é o que o motor do webhook faz com aquele texto — ou a home muda o texto, ou o motor muda as regras.

## Decisão humana necessária

1. Mudar a **home** (cenários honestos) ou mudar as **regras** (ex.: sinal de "falso banco/cartão bloqueado", sinal de "prêmio").
2. Se mudar regras: aceitar o efeito no alerta (precisão 100% / recall 10,7% hoje no dataset sintético, ADR-007).

## Fora de escopo

LLM decidindo alerta (ADR-002).

## Critério de aceite

1. Teste que passa os três textos do hero por `EvolutionDemoService` e confere risco/caso/alerta igual ao que a home afirma.
2. Se regras mudarem: `python backend/scripts/evaluate_dataset.py` rodado, diff de `docs/metrics_v1.md` explicado no commit, zero falso positivo novo no alerta sem justificativa.

## Risco

Regra nova de "falso banco" pode pegar aviso legítimo de banco (o dataset tem hard negatives com banco/código).
