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

## ADR-013 — O app Android funciona sozinho

**Decisão:** o app passa a ler as notificações do WhatsApp e analisar no próprio aparelho, sem permissão de internet. Saem o Firebase, o pareamento e o backend de dispositivos.

**Por quê:** o app só recebia push. Dependia de projeto no Firebase, servidor no ar e de um IP fixo no código, então nunca funcionou fora do emulador.

**Consequência:** ele vê o que está na notificação e nada além disso. O app não envia mensagem: abre o WhatsApp com o texto pronto.

---

## ADR-014 — Um arquivo de regras para três linguagens

**Decisão:** sinais, pesos, limites e conselhos ficam em `regras.json`. Python, Kotlin e JavaScript só fazem a conta. `conferencia.jsonl` guarda mensagens com os pontos esperados, e cada linguagem tem um teste que passa por todas.

**Por quê:** a mesma mensagem não pode ser golpe no celular e normal no site.

---

## ADR-015 — Sai o que não decidia nada

**Decisão:** saem o pipeline com LLM, a Policy Engine, os agentes controlados, a inteligência de padrões, o n8n, a casca Windows, 14 telas e o modelo de eventos. Substitui a ADR-002 na parte da LLM.

**Por quê:** a LLM rodava desligada e em sombra. As telas mostravam conteúdo fixo. Era muito código para ler e manter que não mudava o que acontecia com uma mensagem.

**Consequência:** o caso passou a ser um registro só. Casos de instalações antigas não aparecem no painel novo, e a autorização precisa ser dada de novo. O código antigo continua no git, em `git show 520747e`.

---

## ADR-016 — O site é a ferramenta

**Decisão:** a página pública analisa a mensagem no navegador. A home do Next, que repetia a apresentação, saiu.

**Por quê:** quem chega pelo link quer testar, não ler sobre. E assim funciona em qualquer celular sem instalar nada.

---

## ADR-017 — O app é automático, e prova que está funcionando

**Decisão:** a tela inicial serve para ligar a proteção e ver que ela está ligada. Analisar uma mensagem à mão virou um link no fim, para o que chega por SMS ou e-mail.

**Por quê:** com o campo de colar em primeiro lugar, o app parecia exigir que a pessoa copiasse cada mensagem suspeita. Quem está caindo num golpe não faz isso.

**Consequência:** o botão **Testar agora** publica uma notificação de conversa que passa pelo Android e volta pelo mesmo serviço que lê o WhatsApp. Se o fabricante do celular bloquear o serviço, o aviso não aparece e a pessoa descobre antes de precisar. O app guarda quantas mensagens leu, nunca o texto das comuns.

---

## ADR-018 — O envio real depende do `.env`, e não só do botão

**Decisão:** a trava vale na hora do envio. Sem `AUTH_REQUIRE_SENSITIVE_ROUTES=true` e `EVOLUTION_WEBHOOK_SECRET`, nada sai, mesmo que `DRY_RUN` e `BETA_REAL_SEND_ENABLED` digam que sim. Se o `.env` disser que o envio está desligado, o painel não consegue ligar.

**Por quê:** uma revisão mostrou que, sem login, qualquer programa na rede podia desligar o `DRY_RUN` e trocar o contato de confiança pelo número do golpista. E o que era salvo no painel ganhava do `.env`, então `DRY_RUN=true` não desligava nada depois de um reinício.

**Também:** o aviso não sai se a mensagem veio do próprio contato, saem no máximo 5 avisos a cada 10 minutos, e outro site aberto no navegador não consegue mudar nada na API.

---

## ADR-019 — As regras só veem ASCII

**Decisão:** antes das regras, a mensagem perde acentos e caracteres invisíveis, e o que não for ASCII vira espaço.

**Por quê:** as classes de letra das regex tratam outros alfabetos de um jeito em Python e de outro em JavaScript e no Android. Em 20 mil textos embaralhados, um em cada quatro dava pontos diferentes. Com a mudança, nenhum.

---

## Em aberto

- Conta com código no login não consegue entrar pelo Google.
- Trocar a Evolution API pela API oficial do WhatsApp.
- Testar as regras com golpes reais, com autorização de quem recebeu.
- Assinar o APK e publicar uma versão.
