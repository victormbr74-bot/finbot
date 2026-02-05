# Bot Core (Trader Bot)

Serviço FastAPI responsável por orquestrar sessões de trading semi-automáticas.

## Como executar

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m bot.main
```

A API ficará disponível em `http://localhost:8000`.

## Segurança e boas práticas

- Nunca execute em LIVE sem testar em **PAPER** primeiro.
- Não compartilhe suas chaves de API.
- O checklist é obrigatório e deve ser confirmado com `CONFIRMO`.
- O modo LIVE exige chaves da Binance no `.env`.
- Use limites conservadores de perda por sessão e por trade.

## Endpoints

- `POST /session/start`
- `POST /session/stop`
- `GET /session/status`
- `GET /logs/tail`
- `GET /health`
