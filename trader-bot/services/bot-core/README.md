# Trader Bot - Bot Core

Bot de trading semi-automático baseado em sessões, com controle de risco e múltiplos brokers.

## ⚠️ Avisos Críticos de Segurança

**Este é um sistema de trading com RISCO REAL. Siga estas regras rigorosamente:**

1. **Sempre teste em PAPER mode primeiro** - Simula execução sem risco real
2. **Use capital mínimo em LIVE** - Comece com pequenas quantidades
3. **Nunca deixe rodar sem monitoramento** - Sempre pronto para kill switch
4. **Protejas suas chaves** - Nunca commite `.env` com credenciais no git
5. **Valide a estratégia** - Backtest em PAPER antes de LIVE
6. **Redundância em conectividade** - Monitore falhas de API continuamente

## 📋 Arquitetura Modular

```
bot-core/
├── bot/
│   ├── main.py              # FastAPI entry point
│   ├── config.py            # Dataclasses e validações
│   ├── session.py           # Ciclo de vida da sessão
│   ├── risk_manager.py      # Validações de risco
│   ├── strategy/            # Estratégias
│   │   └── trend_follow.py  # Trend following + filtro volatilidade
│   ├── brokers/             # Integrações com brokers
│   │   ├── base.py          # Interface abstrata
│   │   ├── binance_client.py # Binance REST
│   │   └── xp_client.py     # XP (adapter stub)
│   ├── storage/             # Persistência
│   │   └── sqlite_store.py  # SQLite (sessões, ordens, logs)
│   └── utils/
│       └── logger.py        # Logging estruturado JSON + rotação
├── tests/                   # Testes com pytest
├── requirements.txt
├── .env.example
└── README.md
```

## 🚀 Início Rápido

### 1. Instalação

```bash
cd services/bot-core
python -m venv venv

# Ativar venv (Windows)
venv\Scripts\activate
# ou (Linux/Mac)
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt
```

### 2. Configuração

```bash
# Copiar arquivo de exemplo
cp .env.example .env

# Editar .env (deixar PAPER mode para teste)
# NOTA: Não preencher credenciais em PAPER mode
```

### 3. Rodar em PAPER Mode (Recomendado para começar)

```bash
# Terminal 1: Iniciar servidor API
python -m bot.main

# Deve retornar:
# INFO:     Uvicorn running on http://0.0.0.0:8000

# Terminal 2: Chamar API
curl -X POST http://localhost:8000/session/start \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "PAPER",
    "broker": "binance",
    "strategy": "trend_follow",
    "checklist": {
      "authorized_capital": 1000,
      "max_session_loss_pct": 5,
      "max_trade_loss_pct": 2,
      "allowed_assets": ["BTC", "ETH"],
      "max_trades": 10,
      "session_duration_minutes": 10,
      "confirmation_text": "CONFIRMO"
    }
  }'
```

### 4. Monitorar Status

```bash
# Ver status em tempo real
curl http://localhost:8000/session/status

# Ver últimas linhas de log
curl http://localhost:8000/logs/tail?lines=50

# Health check
curl http://localhost:8000/health
```

### 5. Parar Sessão (Kill Switch)

```bash
curl -X POST http://localhost:8000/session/stop
```

## 🔐 Modos de Execução

### PAPER Mode
- ✅ Sem risco real
- ✅ Usa preços reais (Binance públicos)
- ✅ Simula fills e PnL
- ✅ Ideal para testes e validação
- ✅ **Recomendado**: Comece sempre aqui

### LIVE Mode
- ⚠️ Executa trades de verdade
- ⚠️ Exige chaves válidas no `.env`
- ⚠️ Requer checklist obrigatório
- ⚠️ **Cuidado**: Non-reversível
- ⚠️ **Capital real em risco**

## 📋 Checklist de Segurança

Obrigatório antes de iniciar sessão:

```json
{
  "authorized_capital": 1000,          // Capital que autoriza perder
  "max_session_loss_pct": 5,           // 5% = máx 50 USDT
  "max_trade_loss_pct": 2,             // Por trade individual
  "allowed_assets": ["BTC", "ETH"],    // Apenas estes ativos
  "max_trades": 10,                    // Máximo de trades/sessão
  "session_duration_minutes": 60,      // Duração máxima
  "confirmation_text": "CONFIRMO"      // Confirmação digitada
}
```

**Todos os campos são validados:**
- Capital > 0
- Perdas entre 0 e 100%
- Pelo menos 1 ativo
- Confirmação exata: "CONFIRMO" (case-insensitive)

## 🛑 Critérios Automáticos de Parada

A sessão pará automaticamente se:

1. **Perda máxima atingida** - `current_loss >= authorized_capital * max_session_loss_pct%`
2. **Limite de trades** - Número máximo de trades executados
3. **Timeout** - Duração da sessão expirou
4. **Slippage excessivo** - Slippage estimado > limite configurado
5. **Volatilidade alta** - ATR% > limite máximo configurado
6. **Falha de API** - Perda de conectividade com broker
7. **Kill switch** - Parada manual via POST `/session/stop`

## 🔌 Integrações com Brokers

### Binance (Implementado)

Usar endpoints REST públicos e privados.

```bash
# Configurar em .env
BINANCE_API_KEY=xxx
BINANCE_API_SECRET=xxx

# Modo testnet disponível (para testes)
# Ver em bot/brokers/binance_client.py
```

**Funcionalidades:**
- `get_price(symbol)` - Preço público
- `get_balance(asset)` - Saldo privado
- `place_order(...)` - Coloca ordem (MARKET/LIMIT)
- `get_open_orders()` - Ordens abertas
- `health_check()` - Verifica connectividade

### XP Investimentos (Adapter Stub)

Estrutura preparada com interface idêntica.

```bash
# Para implementar em produção:
# 1. Obter credenciais da API XP
# 2. Substituir métodos em bot/brokers/xp_client.py
# 3. Adicionar tratamento correto de roteamento de ordens
```

## 📊 Estratégias

### Trend Following (Implementado)

Simples e eficaz para tendências:

1. **Detecção de tendência** - SMA (Média Móvel Simples)
2. **Filtro de volatilidade** - ATR (Average True Range)
3. **Entrada acumulativa** - Position sizing inteligente
4. **Sem pyramid** - Tamanho fixo por trade

Parâmetros configuráveis:
```python
sma_period=20              # Período da média móvel
atr_period=14              # Período do ATR
min_volatility=0.5         # Volatilidade mínima
max_volatility=10.0        # Volatilidade máxima
```

## 💾 Armazenamento de Dados

SQLite com tabelas:

1. **sessions** - Metadata de sessões
2. **orders** - Histórico de ordens
3. **events** - Logs estruturados

```bash
# Banco fica em ./data/bot.db
# Automático, sem configuração necessária
```

## 📊 Logs

Sistema de logging estruturado (JSON por linha):

```json
{"timestamp": "2024-02-06T10:30:45.123456", "level": "INFO", "logger": "bot-api", "message": "Sessão iniciada com sucesso", "session_id": "abc123"}
```

**Recursos:**
- Rotação automática (10 MB por arquivo, 5 backups)
- Saída em console + arquivo
- Campos estruturados para análise

```bash
# Ver logs
tail -f logs/bot-api.log
```

## 🧪 Testes

Executar testes com pytest:

```bash
# Todos os testes
pytest tests/

# Com verbosidade
pytest tests/ -v

# Apenas testes de RiskManager
pytest tests/test_risk_manager.py -v

# Com coverage
pip install pytest-cov
pytest tests/ --cov=bot --cov-report=html
```

**Cobertura de testes:**
- ✅ Validação de checklist
- ✅ Validação de risco
- ✅ Critérios de parada automática
- ✅ Rejeição de trades inválidos

## 🔗 API HTTP

### POST /session/start
Inicia nova sessão com configuração.

```bash
curl -X POST http://localhost:8000/session/start \
  -H "Content-Type: application/json" \
  -d '{...}'  # Ver exemplo acima
```

### POST /session/stop
Para sessão (kill switch).

```bash
curl -X POST http://localhost:8000/session/stop
```

### GET /session/status
Status atual.

```bash
curl http://localhost:8000/session/status

# Response
{
  "session_id": "abc123",
  "status": "RUNNING",
  "mode": "PAPER",
  "elapsed_minutes": 5.2,
  "remaining_minutes": 54.8,
  "trades": 2,
  "max_trades": 10,
  "pnl": 15.50,
  "pnl_pct": 1.55,
  "current_loss": 0.0,
  "can_trade": true
}
```

### GET /logs/tail?lines=100
Últimas linhas de log.

```bash
curl http://localhost:8000/logs/tail?lines=50
```

### GET /health
Health check.

```bash
curl http://localhost:8000/health
```

## 🔒 Segurança

### Princípios Implementados

1. **Nunca log de secrets** - API keys são filtradas
2. **Validação com Pydantic** - Todos inputs validados
3. **Modo PAPER obrigatório** - Começa em PAPER, teste antes de LIVE
4. **Kill switch imediato** - Parada controlada em qualquer momento
5. **No-cleartext secrets** - Use variáveis de ambiente (.env)

### Boas Práticas

```bash
# ❌ NUNCA fazer isso
export BINANCE_API_SECRET=12345

# ✅ Usar .env (gitignore)
echo "BINANCE_API_SECRET=12345" > .env
echo ".env" >> .gitignore

# ✅ Em produção, usar gerenciador de secrets
# - AWS Secrets Manager
# - HashiCorp Vault
# - Azure Key Vault
# - etc.
```

## ⚙️ Configurações Avançadas

### Ajustar parâmetros de risco

Em `bot/config.py`:

```python
SessionConfig(
    max_slippage_pct=2.0,              # Slippage máximo (%)
    max_volatility_atr_pct=10.0,       # Volatilidade máxima (%)
    position_size_pct=50.0             # Tamanho por trade (%)
)
```

### Custom logging

```python
from bot.utils.logger import get_logger

logger = get_logger("meu-modulo")
logger.info("Mensagem", campo1=valor1, campo2=valor2)
```

### Extender com nova estratégia

1. Criar arquivo em `bot/strategy/minha_estrategia.py`
2. Herdar ou importar `Strategy` base
3. Implementar método `analyze()`
4. Registrar em `SessionManager`

## 🐛 Troubleshooting

### Bot não conecta à Binance

```bash
# 1. Verificar .env
cat .env | grep BINANCE

# 2. Testar conectividade
curl -s https://api.binance.com/api/v3/ping

# 3. Ver logs
curl http://localhost:8000/logs/tail?lines=20
```

### Session inicia mas não tradeá

```bash
# 1. Verificar status
curl http://localhost:8000/session/status

# 2. Ver logs detalhados com tail
curl http://localhost:8000/logs/tail

# 3. Checar preços dos ativos
# Em PAPER, preços são fakes. Em LIVE, devem ser reais.
```

### Perda de conectividade

Bot para automaticamente se detectar:
- Falha de API
- Dados inconsistentes
- Timeout de requisições

Verifique `current_loss` e logs para debug.

## 📚 Próximos Passos

1. ✅ Completar integração XP (seguir comentários em `bot/brokers/xp_client.py`)
2. ✅ Adicionar mais estratégias (RSI, MACD, etc)
3. ✅ WebSocket para preços em tempo real (aprimoramento performance)
4. ✅ Banco de dados remoto (PostgreSQL para histórico)
5. ✅ Backtesting framework
6. ✅ Otimização de parâmetros (grid search)

## 📞 Suporte

Consulte:
- `README.md` na raiz (instruções gerais)
- Código comentado nos módulos
- Testes em `tests/` para exemplos de uso

## 📄 Licença

Proprietary - Uso apenas autorizado conforme contrato.

---

**Última atualização:** Fevereiro 2025
**Versão:** 0.1.0
