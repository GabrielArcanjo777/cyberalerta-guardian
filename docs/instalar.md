# Instalar o painel

Precisa de Python 3.11 ou mais novo e Node.js 22.

```bash
python iniciar.py            # instala, liga a API e o painel e abre o navegador
python iniciar.py --admin    # cria antes uma conta de administrador
```

Os dados ficam em `cyberalerta_guardian.db`, na pasta do projeto. Ctrl+C desliga tudo.

## Ligar o WhatsApp

A [Evolution API](https://github.com/EvolutionAPI/evolution-api) não é oficial: funciona como o WhatsApp Web, e a Meta pode bloquear o número. Use um que você possa perder.

1. Copie `.env.evolution.example` para `.env.evolution` e preencha `EVOLUTION_API_KEY` e `POSTGRES_PASSWORD` com valores fortes.
2. Copie `.env.example` para `.env` e repita a mesma `EVOLUTION_API_KEY`.
3. Suba a Evolution, com o Docker ligado:

   ```bash
   docker compose --env-file .env.evolution -f docker-compose.evolution.yml up -d
   ```

4. Rode `python iniciar.py`, abra **WhatsApp** no painel, autorize e leia o QR code. O painel cria a instância e configura o webhook sozinho.

No Linux sem Docker Desktop, o contêiner não alcança a API em `127.0.0.1`. Use `python iniciar.py --host 0.0.0.0`, com a porta 8000 fechada no firewall para a rede.

## Enviar aviso de verdade

Vem desligado, e então o aviso só aparece no painel. Para ligar:

1. no `.env`, ponha `AUTH_REQUIRE_SENSITIVE_ROUTES=true`, um valor longo em `EVOLUTION_WEBHOOK_SECRET` e outro em `AUTH_SECRET_KEY`; reinicie e clique em **Reconectar** no painel;
2. crie um administrador com `python iniciar.py --admin`, entre e ative o código no login em **Segurança**;
3. em **WhatsApp**, salve o número do contato e escolha **Ligar envio de verdade**.

Só esse número pode receber mensagem. Com `DRY_RUN=true` no `.env`, o painel não consegue ligar o envio.

Se a mensagem de golpe vier do próprio contato de confiança, como numa conta clonada, o aviso não sai: seria responder ao golpista. O caso fica no painel. Quando o WhatsApp esconde o número de quem mandou, não dá para fazer essa checagem.

## Variáveis

Todas estão comentadas em [`.env.example`](../.env.example). A mais útil no dia a dia é `STORE_FULL_MESSAGE=true`, que guarda o texto da mensagem no caso. O padrão é guardar só pontos e sinais.
