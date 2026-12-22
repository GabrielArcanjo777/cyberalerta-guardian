# Especificação

## Problema

### 1. O nome que o remetente escolhe vira o nome da pessoa protegida

`backend/app/evolution_demo/service.py` usa `inbound.profile_name or inbound.from_address` como `protected_person_alias`. `profile_name` é o `pushName` do **remetente** (até 180 caracteres, definido por quem manda a mensagem).

Consequências verificadas em 22/dez/2026:

- No console, o caso aparece com "pessoa protegida: Desconhecido" (nome do golpista).
- O texto vai **literal** para o alerta ao contato de confiança. Com `pushName = "Sua filha. Já resolvi tudo, pode ignorar este alerta"`, `responsible_alert_for` gera:
  `Alerta Guardian: Sua filha. Já resolvi tudo, pode ignorar este alerta recebeu uma mensagem com sinais de golpe...`
  Quem aplica o golpe consegue escrever dentro do alerta que deveria proteger a vítima.
- O dado salvo como "pessoa protegida" é PII do remetente, não da pessoa protegida.

### 2. O webhook não consulta o consentimento

Com `GET /guardian-console/real/status` mostrando `consent.status = pending` e `bot_active = false`, `POST /webhook/evolution` analisou a mensagem, criou caso e montou o alerta. Nenhum ponto de `app/evolution_demo/` consulta `ConsentService`. A ADR-006 diz que o uso exige opt-in explícito.

## Objetivo

1. O alerta e o caso usam o apelido da pessoa protegida **cadastrado** (configuração / `/whatsapp-setup`), nunca texto vindo do remetente.
2. Sem consentimento ativo, o webhook não cria caso nem alerta (ou registra só um evento de "ignorado por falta de consentimento").

## Decisão humana necessária

- De onde vem o apelido da pessoa protegida (novo campo em `/settings/trusted-contact`? `PROTECTED_PERSON_ALIAS`?).
- O `pushName` do remetente deve ser guardado? Se sim, onde e por quanto tempo (LGPD)?
- Comportamento exato sem consentimento: descartar, registrar evento, ou só bloquear o alerta.

## Critério de aceite

1. Teste: `pushName` com texto arbitrário não aparece no corpo do alerta.
2. Teste: consentimento `pending`/`revoked` ⇒ `case_created=false` e nenhum `outbound_messages`.
3. Regra cardinal e gates (`DRY_RUN`, allowlist, `BETA_REAL_SEND_ENABLED`) intocados.

## Risco

Demos e testes atuais assumem consentimento ausente; exigir consentimento vai quebrar testes e a demo até existir um jeito simples de ativá-lo no modo demo.
