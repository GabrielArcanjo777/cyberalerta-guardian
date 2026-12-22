# Guia de demonstração — CyberAlerta Guardian

## O que existe hoje

`/assisted-demo` mostra três mensagens de exemplo, os sinais que contaram, os pontos e o destino de cada uma. A tela não chama o backend: os dados vêm de `frontend/lib/heroScenarios.json`, e o teste `backend/app/tests/test_home_cumpre_o_que_promete.py` falha se eles deixarem de bater com o motor de regras.

| Arquivo em `docs/assets/` | O que mostra |
| --- | --- |
| `demo.gif` | `/assisted-demo` com as três mensagens |
| `screenshot-message.png` | `/assisted-demo`, golpe do Pix |
| `screenshot-alert.png` | `/assisted-demo`, falso banco e o texto do alerta |
| `screenshot-analyze.png` | `/before-pix` com resultado do backend |
| `screenshot-console.png` | `/family-console` com casos criados pelo webhook, em memória e com `DRY_RUN` |

Foram tiradas com Playwright em 1280×800. Falta gravar o push chegando no app Android.

## Roteiro sugerido para a versão completa (30–60 segundos, ainda pendente)

Requer backend rodando local (`DRY_RUN=true`), login e um contato de confiança cadastrado:

1. **Mensagem suspeita** (0–8s) — texto de entrada real, ex.: *"Mãe, troquei de número, preciso de Pix urgente, não liga agora"*.
2. **Análise de risco** (8–18s) — chamada real a `POST /analyze` ou webhook, retornando score/risco.
3. **Sinais encontrados** (18–25s) — sinais explicáveis identificados (ex.: `urgency`, `pix_or_payment`, `new_number`).
4. **Criação do caso** (25–35s) — o caso aparecendo no Guardian Console **autenticado** com risco, motivo e ação recomendada.
5. **Alerta ao contato de confiança** (35–48s) — alerta simulado (`DRY_RUN=true`) chegando só ao contato de confiança. Se possível, mostrar o push chegando de fato no Android Companion (FCM real).
6. **Painel de acompanhamento** (48–60s) — o responsável revisando e confirmando/rejeitando no console.

## Cuidados ao gravar

- Use dados fictícios (ex.: "Dona Lúcia" e "Gabriel", já usados na demo) — nunca números reais.
- Rode com `DRY_RUN=true`: nenhuma mensagem real deve ser enviada durante a gravação.
- Não exponha `.env`, chaves, tokens ou IPs de rede local na tela.
- GIF com no máximo ~8 MB para não pesar o README.
