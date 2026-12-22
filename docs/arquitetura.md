# Arquitetura

```text
                 backend/app/rules/regras/regras.json
                 (sinais, pesos, limites e conselhos)
                /                 |                  \
        docs/regras.js     app/rules (Python)     RuleEngine.kt
        site, no           API do painel          app Android,
        navegador                                 no aparelho
```

O site e o app não falam com servidor. Só o painel tem backend:

```text
WhatsApp > Evolution API > POST /webhook/evolution
                                  |
             sem autorização ativa: descarta sem ler
             mensagem repetida: ignora
                                  |
                          regras somam pontos
              menos de 40: não guarda nada
              40 ou mais:  abre um caso
              65 ou mais:  avisa o contato, se as travas deixarem
```

## Backend

| Pasta | Responsabilidade |
|---|---|
| `app/rules` | regras e pontuação |
| `app/cases` | casos, decisões, resumo e casos de teste |
| `app/consent` | autorização da pessoa protegida |
| `app/whatsapp/channel.py` | leitura do webhook e envio, com as travas |
| `app/whatsapp/service.py` | o caminho inteiro de uma mensagem |
| `app/whatsapp/pairing.py` | instância, webhook e QR code na Evolution |
| `app/auth` | login, MFA, papéis e auditoria de acesso |
| `app/storage` | SQLite |
| `app/api.py` | rotas |

A API documenta a si mesma em `http://localhost:8000/docs`.

## Travas de envio

`WhatsAppConfig.blocked_reason` precisa deixar passar as três: `DRY_RUN=false`, `BETA_REAL_SEND_ENABLED=true` e destino igual ao contato de confiança. As duas primeiras só valem com login obrigatório e senha no webhook (ADR-018). Os testes desligam uma de cada vez e conferem que nada sai.

## App Android

| Arquivo | Responsabilidade |
|---|---|
| `rules/RuleEngine.kt` | as mesmas contas do backend |
| `watch/WhatsAppListener.kt` | recebe as notificações do WhatsApp |
| `watch/Inbox.kt` | analisa cada mensagem uma vez e guarda só as suspeitas |
| `watch/Notifier.kt` | mostra o aviso e cria a mensagem do botão de teste |
| `ui/` | telas em Compose |

## Mudar uma regra

1. Edite `backend/app/rules/regras/regras.json` e copie para `docs/regras.json`.
2. Atualize os pontos em `conferencia.jsonl` das mensagens que mudaram.
3. Rode `python backend/scripts/medir_regras.py` e veja o que piorou ou melhorou.
