# Decisões

Registro curto do que foi decidido e por quê. Ordem cronológica. Não reescreva uma decisão antiga: adicione uma nova que a substitua.

---

## ADR-001 — O bot nunca responde ao remetente

**Decisão:** nenhuma mensagem de saída vai para quem enviou. O único destino possível é o contato de confiança.

**Por quê:** responder confirma que o número está sendo monitorado e pode ser usado contra a própria vítima.

**Consequência:** todo caminho de envio precisa validar o destinatário contra o cadastro, não contra a origem.

---

## ADR-002 — Regras determinísticas decidem; LLM sugere

**Decisão:** quem cria caso e dispara alerta é o motor de regras. A LLM produz insumo estruturado e não aciona nada.

**Por quê:** LLM alucina e é alvo de prompt injection. Um alerta falso destrói a confiança; um alerta perdido é pior ainda.

**Consequência:** existe `PolicyEngine` separado, versionado, que combina regras + LLM numa decisão auditável (`DISCARD` / `REVIEW` / `AUTO_ALERT`).

---

## ADR-003 — Explicabilidade total nos alertas

**Decisão:** todo alerta cita sinais nomeados. Não existe score sem motivo.

**Por quê:** a pessoa protegida precisa entender por que aquilo foi sinalizado, ou ignora o aviso.

---

## ADR-004 — Contato de confiança em vez de ação automática

**Decisão:** o sistema avisa uma pessoa e ela decide.

**Por quê:** o contexto que falta ao sistema está com quem conhece a vítima.

---

## ADR-005 — Nada de envio real por padrão

**Decisão:** `DRY_RUN=true`, allowlist re-pinada e `BETA_REAL_SEND_ENABLED` obrigatório para envio real.

**Por quê:** um teste mal configurado não pode mandar mensagem para número real.

**Consequência:** qualquer PR que afrouxe isso precisa de aprovação humana explícita.

---

## ADR-006 — Auditoria e consentimento como requisito, não feature

**Decisão:** o sistema lê mensagens de terceiros. Toda decisão é rastreável e o uso exige opt-in explícito.

**Por quê:** sem trilha e sem consentimento, o produto é ilegal no Brasil (LGPD), independente de funcionar.

---

## ADR-007 — Métrica de dataset sintético não é métrica de produção

**Decisão:** números de precisão/recall só valem contra o dataset interno e são publicados como regressão.

**Por quê:** o dataset foi gerado, não coletado. Serviria para enganar quem lê rápido.

---

## ADR-008 — Job de CI que falha não pode aparecer verde

**Decisão:** `continue-on-error` só enquanto existir uma demanda aberta para tirar. O e2e voltou a ser bloqueante na demanda 002.

**Por quê:** o e2e e o Android falharam em todo push por quase uma semana e o PR continuava verde. Um check que não bloqueia vira decoração.

**Consequência:** a causa de um job vermelho vai para `demandas/` com o trecho do log em `fontes/`.

---

## ADR-009 — Procedimentos repetidos viram skill em `.agents/skills/`

**Decisão:** o que um agente (ou eu) executa mais de uma vez — verificar o projeto, rodar o e2e, medir o dataset — vira uma pasta com `SKILL.md` e, quando faz sentido, um script.

**Por quê:** a tabela antiga em `agents/skills.md` listava comandos, mas não dizia pré-requisito nem quando a tarefa está pronta. O e2e, por exemplo, só roda se `python` no PATH tiver o `uvicorn`.

**Consequência:** `agents/skills.md` virou `.agents/skills/README.md`, um índice.

---

## ADR-010 — O safety gate de envio vem antes da configuração do canal

**Decisão:** no `EvolutionDemoAdapter`, `DRY_RUN`, `BETA_REAL_SEND_ENABLED` e a allowlist são avaliados **antes** de checar se a Evolution API está configurada. Se o gate bloqueia, o alerta é simulado (`simulated=true`, sem retry), mesmo sem instância configurada.

**Por quê:** na demo local (padrão: `DRY_RUN=true`, sem Evolution) o alerta ao contato de confiança saía como `failed` e `retryable`, e o caso aparecia como "contato não avisado". O fluxo principal parecia quebrado justamente na postura segura.

**Consequência:** nenhum gate foi afrouxado — a rede continua só sendo tocada com gate aberto **e** Evolution configurada. Com gate aberto e sem configuração, o resultado continua `failed` (`evolution_demo_not_configured`).

---

## ADR-011 — Sem consentimento ativo, o webhook descarta a mensagem

**Decisão:** o webhook consulta o consentimento antes de tudo. Pendente, revogado ou com o bot desligado: a mensagem é descartada, sem análise, caso, alerta nem conteúdo gravado. Fica só um registro de auditoria dizendo que houve um descarte. O apelido no caso e no alerta vem do cadastro do consentimento. O `pushName` do remetente não é usado nem guardado.

**Por quê:** a ADR-006 já exigia opt-in, mas nada no webhook conferia. E o `pushName` é escrito por quem manda a mensagem: um golpista podia colocar "pode ignorar este alerta" dentro do próprio alerta.

**Consequência:** a instalação começa parada. O opt-in fica em `/whatsapp-setup`. O MVP atende uma pessoa protegida por instalação.

---

## ADR-012 — Um motor de risco só

**Decisão:** `/analyze`, `/intake`, chat simulado e webhook usam `RISK_RULES` e os mesmos limiares (40 vira caso, 65 avisa o contato). As regras ganharam os sinais `fake_bank` e `prize_lure`. Os exemplos da home e da demo ficam num JSON que um teste do backend confere.

**Por quê:** eram dois motores, e a mesma mensagem dava 85 numa tela e 65 no webhook. A home prometia "falso banco" e "link falso", que o motor não pegava.

**Consequência:** no dataset sintético, o alerta foi de 16 para 20 golpes em 150 e os casos de 87 para 92, sem nenhum alarme falso novo.

---

## Em aberto

- Migrar de Evolution API (não oficial) para WhatsApp Cloud API (Meta).
- Persistência: SQLite → Postgres com migrações.
- Rate limit e idempotência: memória → Redis.
- Observabilidade: logging estruturado + tracing.
