# Trader Bot (Monorepo)

> **Aviso importante:** não existe "ganhar dinheiro sem risco". Trading envolve perdas e volatilidade. Use este projeto apenas para fins educacionais e teste em ambiente controlado.

## Estrutura

- `services/bot-core`: serviço FastAPI do robô
- `apps/control-panel`: painel web em React + Vite
- `infra/docker-compose.yml`: orquestração local

## Como rodar em PAPER primeiro

1. Configure o bot-core:
   ```bash
   cd services/bot-core
   cp .env.example .env
   ```
2. Inicie o serviço:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python -m bot.main
   ```
3. Inicie o painel:
   ```bash
   cd apps/control-panel
   npm install
   cp .env.example .env
   npm run dev
   ```

## Docker

```bash
cd infra
docker-compose up --build
```

## Configurando chaves da Binance

- Edite `services/bot-core/.env` e preencha `BINANCE_API_KEY` e `BINANCE_API_SECRET`.
- Para operar em LIVE, também selecione `mode=LIVE` no painel e confirme o checklist.

## Boas práticas de risco

- Comece com capital baixo e limites conservadores.
- Defina perda máxima por sessão e por trade antes de iniciar.
- Não opere em LIVE sem validar a estratégia em PAPER.
- Interrompa a sessão com o Kill Switch ao notar comportamento anormal.
