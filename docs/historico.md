# Histórico

O que já foi feito, em ordem, tirado do `git log`. Cada fase cita os commits principais para quem quiser ver o código daquela época (`git show <hash>`).

Para o **porquê** das escolhas, ver [`decisoes.md`](decisoes.md). Para **como** o trabalho foi feito, ver [`como-foi-feito.md`](como-foi-feito.md).

---

## Fase 1 — Protótipo (30–31/mai/2026)

Primeira versão: API FastAPI que analisa uma mensagem e devolve score de risco, mais um painel Next.js.

- `bcf1217` protótipo inicial
- `431b7e4` canal simples de entrada (chatbot)
- `07bdc91` console de casos para o responsável
- `d504b44` escalonamento para o círculo de confiança
- `385a93e` fluxo assistido de "prova de confiança" (checklist antes de pagar)
- `e2c1fb3` demo guiada sem dados reais

## Fase 2 — Canais e autenticação (18–21/jun/2026)

- `bfb9975` contrato de adapter de canal (o resto do sistema não sabe de onde veio a mensagem)
- `5fa747b` fluxo "dual bot" (um lado conversa com a pessoa protegida, outro avisa o responsável)
- `ce3bcfc` controles de consentimento no console
- `a3be6f0` beta com n8n atrás de allowlist de números
- `bdabeac`, `0fe2b86` login com Argon2id, MFA/TOTP, códigos de recuperação, Google OIDC e RBAC

## Fase 3 — WhatsApp real, limpeza e motor híbrido (08–12/jul/2026)

- `e9ce452` canal WhatsApp via Evolution API, persistência SQLite
- `56a33a4`, `4ab40e5`, `6a23e03` remoção do canal Twilio e de código morto
- `4eece41` primeiro CI: `pytest` + `tsc` + `eslint`
- `8d57151` **regra cardinal**: o bot só fala com o contato de confiança, nunca com o remetente
- `224e6c2` alerta por WhatsApp só para risco alto
- `00ff7e6` bug: caminho relativo do SQLite criava dois bancos diferentes
- `87e5b28` bug: sessão expirava em 15 min
- `1f4f809` abstração de provedor de LLM
- `254083e`, `7d9f604`, `9e35fd0` pipeline híbrido: avaliação determinística, Policy Engine, sanitização de PII, defesa contra prompt injection e eventos de auditoria
- `da43c9b` dataset rotulado v1 (305 mensagens sintéticas) e métricas medidas
- `2032ef2` testes e2e com Playwright
- `3aef846` fail-fast em produção e idempotência com TTL
- `de91916` preparação de deploy em servidor

## Fase 4 — Dispositivos, Android e Windows (18–19/jul/2026)

- `a577974` `Organization` como fronteira de isolamento
- `38715d5` pareamento de dispositivo com teste de IDOR entre organizações
- `2b6e49a` push real via FCM com ACK
- `7926ea2` revogação de dispositivo
- `586712a` app Android (Kotlin/Compose): pareamento, push, ACK
- `18f4b26` build real do Android revelou 2 bugs que a leitura do código não mostrava
- `e3553c6` casca Windows em Tauri
- `fe51787` regras para golpes de INSS/benefício e falsa ameaça judicial
- `87e7d64` licença Elastic 2.0

## Fase 5 — Honestidade e qualidade (set–nov/2026)

- `b5e97ee` README reescrito sem marketing, com o que **não** funciona
- `d73eac9` estrutura para agentes: `AGENTS.md`, `contexto.md`, `decisoes.md`, `demandas/`
- `1de78a5` CI ganha `ruff`, cobertura, e2e e Android; o `ruff` achou um `import pytest` faltando que escondia uma falha de teste

## Fase 6 — CI inteiro verde (23/nov/2026)

Demanda [`002-e2e-e-android-no-ci`](../demandas/002-e2e-e-android-no-ci/README.md).

- E2E: 18 de 25 testes falhavam porque o Next 16 bloqueia `/_next/*` vindo de `127.0.0.1`. Corrigido com `allowedDevOrigins`; o job deixou de ser opcional.
- Android: o job morria no `setup-android` tentando instalar o pacote `tools`, que não existe mais.
- `docs/metrics_v1.md` estava desatualizado desde julho. Regenerado: o alerta pega 16 de 150 golpes (antes registrava 15).
- Skills reutilizáveis em `.agents/skills/`, este histórico e `referencias.md`.

## Fase 7 — Auditoria e fluxo demo ponta a ponta (22/dez/2026)

Branch `melhorias-auditoria`. Auditoria completa (ruff, pytest, tsc, eslint, Playwright) e correções pequenas para o fluxo principal funcionar em modo demo.

> Nota: o repositório público tem o histórico condensado num único commit. Os hashes citados nas fases 1–6 vêm do repositório original e não existem aqui (`git show <hash>` não funciona neste clone).

- Alerta em `DRY_RUN` sem Evolution configurada aparecia como **falha** (`status=failed`, `guardian_notified=false`) em vez de simulado. O gate de envio agora é avaliado antes da configuração do canal (ADR-010). Teste: `backend/app/tests/test_fluxo_demo_dry_run.py`.
- Home quebrava a hidratação em todo carregamento no `npm run dev`: um overlay de diagnóstico (`MotionDiagnostic`) lia `window` durante o render e ainda aparecia na tela da demo. Removido. Teste: `frontend/e2e/hydration.spec.ts`.
- Preferência de movimento `system` virava `enabled` no script anti-flash do layout: com o SO pedindo movimento reduzido, a animação do hero rodava até a hidratação. Era a causa do teste `system + OS reduce` instável com 2 workers. Corrigido em `frontend/app/layout.tsx`; teste novo em `frontend/e2e/hydration.spec.ts`.
- `/ml-lab` anunciava `POST /analisar` e `POST /analisar-url` como prontos, mas esses endpoints não existem no backend: a tela mostrava sempre o mesmo resultado fixo como se fosse análise real. Agora avisa "Modo demonstração" e aponta para `/before-pix` (que usa o `POST /analyze` real). Teste: `frontend/e2e/ml-lab.spec.ts`.
- Job Android do CI ainda tinha `continue-on-error: true`, contra a ADR-008: três PRs do Dependabot quebravam o Android e apareciam verdes. O job passa a bloquear (estava verde na `main`).
- Regra `unknown_link` não reconhecia link encurtado sem `http(s)://` (ex.: `bit.ly/xz9-premio`, exemplo usado na própria home): score 0. Agora reconhece encurtadores comuns. `evaluate_dataset.py` rodado: métricas do dataset v1 idênticas (16/0/134/155 no alerta; 87/3/63/152 no caso) — o dataset não tem link sem esquema. Teste: `backend/app/tests/test_regra_link_encurtado.py`.
- `backend/scripts/demo_fluxo.py`: o fluxo principal (mensagem → sinais → caso → alerta simulado ao contato de confiança) num comando, em memória, sem `.env` e sem rede. Teste: `backend/app/tests/test_script_demo_fluxo.py`. README, `LOCAL_SETUP.md` e índice de skills atualizados (contagens: 371 testes backend, 28 e2e; `create_admin.py` fica na raiz, não em `backend/`).
- Achados que dependem de decisão humana viraram demandas, sem mudança de código: [`003`](../demandas/003-home-promete-mais-que-o-detector/README.md) (home promete detecção que o motor não faz; dois motores de risco) e [`004`](../demandas/004-nome-do-remetente-no-alerta-e-consentimento/README.md) (nome do remetente entra no alerta; webhook não checa consentimento).

## Fase 8 — Demandas 003 e 004, telas ligadas ao backend e visual novo (22/dez/2026)

Branch `demandas-003-004-e-telas`.

- Demanda [`004`](../demandas/004-nome-do-remetente-no-alerta-e-consentimento/README.md): consentimento obrigatório no webhook e nome do remetente fora do alerta (ADR-011).
- Demanda [`003`](../demandas/003-home-promete-mais-que-o-detector/README.md): sinais `fake_bank` e `prize_lure`, e um motor de risco só (ADR-012).
- `/before-pix` e `/recovery` quebravam quando o backend respondia: a tela esperava campos que só existiam no resultado simulado. Agora mostram o que a API devolve e avisam quando ela não responde.
- Mensagem com a palavra "fraude" ou "phishing" derrubava a análise com erro 500, por causa de um filtro de palavras. Filtro removido.
- `/intake` ganhou backend (`/intake/redact-preview` e `/intake/analyze`), `/integrations` lê o estado real dos canais e `/ml-lab` saiu (redireciona para `/before-pix`).
- Home, demo e página pública refeitas com exemplos reais. Fonte de títulos própria, a Pausa (`scripts/fonte/gerar_pausa.py`).
- Saíram o `framer-motion`, os resultados simulados sem uso e cerca de 2 mil linhas de CSS.
- `python iniciar.py` instala e liga tudo. Antes eram dois terminais, e o login do admin nunca funcionava seguindo o guia: a conta era criada na memória de outro processo.
- Teste de ponta a ponta sem simular login nem API: conta nova, consentimento, golpe pelo webhook, caso no console e decisão (`frontend/e2e/consentimento.spec.ts`).

## Fase 9 — Projeto enxuto e app que funciona no celular (22/dez/2026)

Branch `simplifica-guardian`. Caminhos citados nas fases anteriores podem não existir mais.

- App Android refeito: lê o WhatsApp e analisa no aparelho (ADR-013).
- O app abre na proteção automática e tem um teste que qualquer pessoa pode fazer no próprio celular (ADR-017). Se o serviço cair, ele pede para voltar e lê o que chegou nesse meio-tempo.
- Um arquivo de regras para Python, Kotlin e JavaScript (ADR-014).
- `/dashboard`, `/pilot`, `/global` e `/help-network`, que tinham conteúdo fixo, viraram o `/painel`, com casos de teste fictícios que passam pelas regras.
- Saiu o que não decidia nada (ADR-015): o backend foi de 17,6 mil linhas para 3,4 mil, sem contar testes.
- Site refeito como ferramenta (ADR-016).
- O painel cria a instância da Evolution e liga o webhook. Antes nenhum guia dizia como fazer isso, e o QR code não aparecia numa instalação nova.
- Mensagem repetida é reconhecida mesmo depois de reiniciar.
- CI roda o app num Android emulado.
- Revisão do próprio código por outro agente, com os defeitos provados antes do conserto: travas de envio que dava para furar sem login (ADR-018), caso perdido quando algo falhava no meio, API parada durante o envio, sessão que continuava aberta depois de sair e pontos diferentes entre as linguagens (ADR-019).
- A Evolution guarda só a conexão. Antes ela gravava toda conversa no banco dela, o que contrariava a promessa de não guardar mensagem comum.
- No servidor, a Evolution ganhou saída para a internet. Sem isso, o QR code nunca conectaria.
- Dependências com falha de segurança conhecida atualizadas. `npm audit` e `pip-audit` sem avisos.
