# CyberAlerta Guardian

[![CI](https://github.com/GabrielArcanjo777/cyberalerta-guardian/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/GabrielArcanjo777/cyberalerta-guardian/actions/workflows/ci.yml)

Mostra o que numa mensagem de WhatsApp costuma ser golpe, antes do Pix.

**[Testar no navegador](https://gabrielarcanjo777.github.io/cyberalerta-guardian/)**, no celular ou no computador, sem instalar nada.

![Site: a mensagem falsa de Pix com os trechos de golpe marcados em amarelo](docs/assets/og.png)

## As três partes

| Parte | O que faz | Precisa de |
|---|---|---|
| **Site** (`docs/`) | Analisa a mensagem que você colar. A conta roda no navegador e nada é enviado. | só o link |
| **App Android** (`apps/android/`) | Lê as notificações do WhatsApp e avisa na hora. Não tem permissão de internet. | Android 8 ou mais novo |
| **Painel** (`frontend/` e `backend/`) | Para cuidar de outra pessoa: cada golpe vira um caso e o contato de confiança é avisado. | Python, Node e, para o WhatsApp, Docker |

As três usam o mesmo arquivo de regras, [`regras.json`](backend/app/rules/regras/regras.json), e dão os mesmos pontos em [332 mensagens de conferência](backend/app/rules/conferencia/conferencia.jsonl). Um teste em cada linguagem garante isso.

## No celular

<img src="docs/assets/app-inicio.webp" width="240" alt="Tela inicial do app: vigiando o WhatsApp, com o botão de teste e uma mensagem suspeita"> <img src="docs/assets/app-golpe.webp" width="240" alt="Resultado: tem cara de golpe, com os trechos marcados">

1. Entre no GitHub. Na aba [Actions](https://github.com/GabrielArcanjo777/cyberalerta-guardian/actions/workflows/ci.yml), abra a última execução verde e baixe `guardian-apk`.
2. Instale o APK no celular. Para trocar por uma versão nova, desinstale a antiga antes: cada versão de teste tem uma assinatura diferente.
3. Abra o app, toque em **Ativar** e ligue a chave do Guardian. Se o Android bloquear, toque em **Abrir informações do app**, nos três pontos e em **Permitir configurações restritas**.
4. Toque em **Testar agora**. O app cria uma mensagem falsa de golpe e o aviso precisa aparecer sozinho.

Depois disso não é preciso abrir o app: ele lê cada mensagem que chega e avisa se parecer golpe.

O app nunca manda mensagem sozinho. O botão de avisar abre o WhatsApp com o texto pronto, e quem envia é você.

## Painel

```bash
git clone https://github.com/GabrielArcanjo777/cyberalerta-guardian
cd cyberalerta-guardian
python iniciar.py
```

Crie a conta e clique em **Carregar casos de teste**: são mensagens inventadas que passam pelas regras de verdade. Para ligar um WhatsApp, siga [docs/instalar.md](docs/instalar.md).

![Painel com casos de teste](docs/assets/painel.webp)

## Como decide

Cada regra é um sinal com peso fixo: `Pix ou pagamento +25`, `número novo +20`, `código ou token +35`. A soma vai de 0 a 100.

| Pontos | O que acontece |
|---|---|
| 0 a 39 | nada, e a mensagem não é guardada |
| 40 a 64 | pede atenção e vira caso no painel |
| 65 a 100 | alerta: o contato de confiança é avisado |

Quem mandou a mensagem nunca recebe resposta. No painel, sem a autorização da pessoa, a mensagem é descartada sem ser lida, e o envio real vem desligado. Ligado, são no máximo 5 avisos a cada 10 minutos.

## O que não funciona

- **Deixa golpe passar.** Em 150 golpes de teste, 20 dão alerta, 72 pedem atenção e 58 passam. Nas 155 mensagens comuns, nenhuma dá alerta e 3 pedem atenção. As mensagens são inventadas com ajuda de IA, então o número com golpe real pode ser outro ([metricas.md](docs/metricas.md)).
- O WhatsApp do painel usa a Evolution API, que não é oficial. O número pode ser bloqueado.
- O app lê o que aparece na notificação. Se a prévia estiver desligada, ou se a conversa estiver aberta na tela, ele não vê a mensagem.
- As regras só entendem português.
- O APK é de teste, sem assinatura de loja.

## Testes

```bash
pip install -r backend/requirements-dev.txt
cd frontend && npm ci && npx playwright install chromium

cd backend && python -m pytest -q                        # regras, casos, travas de envio e login
cd frontend && npx playwright test                       # site e painel, tela de computador e de celular
cd apps/android && ./gradlew testDebugUnitTest           # regras em Kotlin
cd apps/android && ./gradlew connectedDebugAndroidTest   # app num celular ou emulador
```

O CI roda tudo, inclusive o app num Android emulado, onde uma notificação de conversa de verdade precisa virar aviso.

## Mais

- [Como foi feito](docs/como-foi-feito.md), com o que foi feito com IA
- [Arquitetura](docs/arquitetura.md), [decisões](docs/decisoes.md) e [histórico](docs/historico.md)
- [Instalar](docs/instalar.md) e [servidor](docs/servidor.md)

Licença em [LICENSE](LICENSE). Fonte de texto: Onest, de Simpals (SIL OFL 1.1). Fonte de títulos: Pausa, desenhada para o projeto em `scripts/fonte/gerar_pausa.py`.
