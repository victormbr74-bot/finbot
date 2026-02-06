# Trader Bot - Monorepo

Bot de trading semi-automático baseado em sessões, com painel web de controle.

**⚠️ AVISOS CRÍTICOS:**
- Este sistema executa trades com **RISCO REAL de perda de dinheiro**
- Sempre teste primeiro em **PAPER mode**
- Nenhuma estratégia garante lucros
- Use apenas capital que sua está disposto a perder
- Monitore a sessão continuamente

## 📦 Estrutura do Monorepo

```
trader-bot/
├── services/
│   └── bot-core/              # Bot Python (FastAPI)
│       ├── bot/               # Código-fonte
│       │   ├── main.py        # API HTTP
│       │   ├── session.py     # Gerenciador de sessão
│       │   ├── config.py      # Dataclasses e validações
│       │   ├── risk_manager.py # Controle de risco
│       │   ├── strategy/      # Estratégias
│       │   ├── brokers/       # Integrações (Binance, XP)
│       │   ├── storage/       # Persistência SQLite
│       │   └── utils/         # Logging, etc
│       ├── tests/             # Testes pytest
│       ├── requirements.txt
│       ├── .env.example
│       └── README.md
│
├── apps/
│   └── control-panel/         # Web UI (React + Vite + TypeScript)
│       ├── src/
│       │   ├── components/    # React components
│       │   ├── services/      # API client
│       │   └── App.tsx
│       ├── index.html
│       ├── package.json
│       ├── tsconfig.json
│       ├── vite.config.ts
│       ├── .env.example
│       └── README.md
│
├── infra/
│   ├── Dockerfile.bot         # Build do bot Python
│   ├── Dockerfile.panel       # Build do painel React
│   ├── docker-compose.yml     # Orquestração
│   └── volumes/               # Dados persistidos
│
└── README.md                  # Este arquivo
```

## 🚀 Início Rápido

### Opção 1: Docker (Recomendado)

```bash
cd infra

# Subir tudo (bot + painel)
docker-compose up

# Acessar
# Bot: http://localhost:8000
# Painel: http://localhost:3000
```

### Opção 2: Local (Desenvolvimento)

#### Terminal 1 - Bot Python

```bash
cd services/bot-core

# Criar venv
python -m venv venv

# Ativar
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instalar
pip install -r requirements.txt

# Rodar
python -m bot.main

# Acessa em http://localhost:8000
```

#### Terminal 2 - Painel React

```bash
cd apps/control-panel

# Instalar
npm install

# Rodar em dev
npm run dev

# Acessa em http://localhost:3000
```

## 📋 Fluxo de Uso

### 1. Acessar Painel
Abra http://localhost:3000 no navegador.

### 2. Configurar Sessão
Preencha o formulário:
- Mode: Escolha entre **PAPER** (recomendado) ou **LIVE**
- Broker: Binance ou XP
- Ativos permitidos: Ex: BTC,ETH,USDT
- Limites de risco: Capital, % perda máxima, etc
- Confirmação: Digite "CONFIRMO"

### 3. Iniciar Sessão
Clique "Iniciar Sessão"

### 4. Monitorar
- **Status**: Tempo, trades, PnL em tempo real
- **Logs**: Console com todos os eventos
- **Stop**: Botão kill switch sempre disponível

### 5. Parar Sessão
Clique "Parar Sessão (Kill Switch)" ou aguarde timeout automático.

## 🔐 Segurança

### Boas Práticas

1. **Comece SEMPRE em PAPER mode**
   ```bash
   # Em .env do bot
   BOT_MODE=PAPER
   ```

2. **Xonfigure credenciais com segurança**
   ```bash
   # NUNCA commite .env com secrets
   echo ".env" >> .gitignore
   echo "*.env" >> .gitignore
   
   # Copiar exemplo
   cp services/bot-core/.env.example services/bot-core/.env
   
   # Editar .env com suas credenciais
   # BINANCE_API_KEY=...
   # BINANCE_API_SECRET=...
   ```

3. **Use HTTPS em produção**
   ```bash
   # nginx/traefik para SSL
   # Bot em rede privada interna
   ```

4. **Monitore continuamente**
   - Painel sempre visível
   - Pronto para kill switch
   - Alertas configurados

### Checklist de Segurança (Obrigatório)

Antes de LIVE mode, valide:

- ✅ Capital autorizado apropriado
- ✅ Máximo de perda por sessão definido
- ✅ Máximo de perda por trade definido
- ✅ Lista de ativos restrita
- ✅ Limite de trades por sessão
- ✅ Duração máxima de sessão
- ✅ Confirmação digitada: "CONFIRMO"

## 🤖 Componentes

### Bot Core (Python)

**Responsável por:**
- Executar trades automaticamente
- Validação de risco
- Integração com brokers
- Persistência de dados
- API HTTP para controle

**Tecnologias:**
- Python 3.11+
- FastAPI (HTTP)
- Requests (API calls)
- SQLite (Storage)
- Pytest (Tests)

**Modos:**
- **PAPER**: Simula fills, sem risco real
- **LIVE**: Executa com verdade com chaves reais

### Painel Web (React)

**Responsável por:**
- Interface de usuário
- Configuração de sessão
- Monitoramento em tempo real
- Console de logs
- Kill switch

**Tecnologias:**
- React 18
- TypeScript
- Vite (bundler)
- Axios (HTTP client)
- CSS Grid/Flexbox

## 📊 Modelo de Dados

### Sessão

```typescript
{
  session_id: "abc123",
  status: "RUNNING" | "STOPPED" | "ERROR",
  mode: "PAPER" | "LIVE",
  start_time: "2025-02-06T10:30:45Z",
  end_time: null,
  trades: 2,
  pnl: 15.50,        // PnL em USDT
  pnl_pct: 1.55,     // PnL em %
  current_loss: 0.0  // Perda acumulada
}
```

### Ordem

```typescript
{
  order_id: "xyz789",
  symbol: "BTCUSDT",
  side: "BUY" | "SELL",
  quantity: 0.1,
  price: 50000.0,
  status: "FILLED" | "PENDING" | "CANCELLED",
  timestamp: "2025-02-06T10:35:22Z"
}
```

## 🔌 APIs do Bot

### Start Session
```bash
POST /session/start
Content-Type: application/json

{
  "mode": "PAPER",
  "broker": "binance",
  "strategy": "trend_follow",
  "checklist": {
    "authorized_capital": 1000,
    "max_session_loss_pct": 5,
    "max_trade_loss_pct": 2,
    "allowed_assets": ["BTC", "ETH"],
    "max_trades": 10,
    "session_duration_minutes": 60,
    "confirmation_text": "CONFIRMO"
  }
}
```

### Stop Session
```bash
POST /session/stop
```

### Get Status
```bash
GET /session/status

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
  "can_trade": true
}
```

### Get Logs
```bash
GET /logs/tail?lines=100
```

### Health
```bash
GET /health
```

## 🧪 Testes

### Bot Core

```bash
cd services/bot-core

# Ativar venv
source venv/bin/activate  # ou venv\Scripts\activate no Windows

# Rodar testes
pytest tests/ -v

# Coverage
pytest tests/ --cov=bot --cov-report=html
```

Testes cobrem:
- Validação de checklist
- Avalição de risco
- Critérios de parada automática
- Validação de entrada de trades

### Painel

```bash
cd apps/control-panel

# Type checking
npm run type-check

# Lint
npm run lint
```

## 📝 Estratégias

### Trend Following (Implementado)

Simples e robusta strategy baseada em:

1. **Detecção de tendência** - SMA (Média Móvel Simples)
   - Período: 20 barras (configurável)
   - Entra quando preço > SMA * 1.01
   - Sai quando preço < SMA * 0.99

2. **Filtro de volatilidade** - ATR (Average True Range)
   - Período: 14 barras
   - Range: 0.5% a 10% (configurável)
   - Evita mercados muito voláteis ou imóveis

3. **Position sizing** - Fração do capital
   - Tamanho: 50% do capital por trade (configurável)
   - Pré-calcula quantidade baseado em preço atual

### Próximas Estratégias

- RSI + Suporte/Resistência
- MACD cruzamentos
- Bollinger Bands
- Volume profile

## 🔄 Integração com Brokers

### Binance (✅ Implementado)

Usa REST API pública (preços) e privada (ordens).

**Endpoints:**
- `GET /api/v3/ticker/price` - Preço atual
- `GET /api/v3/account` - Saldo
- `POST /api/v3/order` - Coloca ordem
- `GET /api/v3/openOrders` - Ordens abertas

**Configuração:**
```bash
BINANCE_API_KEY=your_key
BINANCE_API_SECRET=your_secret
```

Obter em: https://www.binance.com/en/account/api-management

### XP Investimentos (🔄 Adapter Stub)

Estrutura preparada para integração futura.

**Para implementar:**
1. Obter credenciais da API XP
2. Editar `bot/brokers/xp_client.py`
3. Implementar autenticação
4. Mapeamento de ordens XP → estrutura comum
5. Testes

## 💾 Persistência

### SQLite

Banco local (`./data/bot.db`) com tabelas:

- **sessions** - Metadata de sessões
- **orders** - Histórico de operações
- **events** - Logs estruturados

Permite:
- Recuperar histórico de sessões
- Auditoria de trades
- Análise de performance

## 📊 Logs

Formato JSON estruturado (1 linha por event):

```json
{
  "timestamp": "2025-02-06T10:35:22.123456",
  "level": "INFO",
  "logger": "bot-api",
  "message": "Ordem colocada: BTCUSDT",
  "session_id": "abc123",
  "symbol": "BTCUSDT",
  "side": "BUY",
  "quantity": 0.1,
  "price": 50000.0
}
```

**Benefícios:**
- Fácil parsing em ferramentas ELK
- Busca e filtragem com grep/jq
- Schema consistente
- Rotação automática (10 MB limite)

## 🚀 Deploy

### Docker (Produção)

```bash
cd infra

# Build
docker-compose build

# Run
docker-compose up -d

# Logs
docker-compose logs -f bot-core
docker-compose logs -f control-panel

# Stop
docker-compose down
```

### Volumes Persistidos

```bash
# Log do bot
volumes/bot-logs/

# Banco de dados
volumes/bot-data/bot.db
```

### Configuração em Produção

```bash
# infra/.env (não colocar no git)
BINANCE_API_KEY=...
BINANCE_API_SECRET=...
```

## ⚙️ Configurações Avançadas

### Parâmetros de Risco

Em `bot/config.py`:

```python
SessionConfig(
    max_slippage_pct=2.0,           # % máximo slippage
    max_volatility_atr_pct=10.0,    # ATR máximo
    position_size_pct=50.0          # % do capital por trade
)
```

### Estratégia

```python
TrendFollowStrategy(
    sma_period=20,                  # Período SMA
    atr_period=14,                  # Período ATR
    min_volatility=0.5,             # ATR min%
    max_volatility=10.0             # ATR max%
)
```

## 🐛 Troubleshooting

### Bot não conecta à Binance

```bash
# 1. Checar conectividade
curl -s https://api.binance.com/api/v3/ping

# 2. Verificar chaves em .env
cat services/bot-core/.env | grep BINANCE

# 3. Ver logs do bot
docker logs trader-bot-core | tail -50
```

### Sessão não incia

```bash
# 1. Verificar resposta da API
curl -X POST http://localhost:8000/session/start \
  -H "Content-Type: application/json" \
  -d '...'

# 2. Ver logs detalhados
curl http://localhost:8000/logs/tail?lines=100
```

### Painel não carrega

```bash
# 1. Verificar se bot está rodando
curl http://localhost:8000/health

# 2. Verificar VITE_BOT_API_URL
cat apps/control-panel/.env | grep VITE_BOT_API_URL

# 3. Console do navegador (F12)
```

## 📈 Próximos Passos

- [ ] WebSocket para logs em tempo real
- [ ] Backtesting framework
- [ ] Mais estratégias (RSI, MACD, BB)
- [ ] PostgreSQL para histórico
- [ ] Otimização de parâmetros (grid search)
- [ ] Alertas e notificações
- [ ] Mobile app nativo
- [ ] A/B testing de estratégias

## 📚 Documentação

- [Bot Core README](services/bot-core/README.md) - Detalhes técnicos do bot
- [Control Panel README](apps/control-panel/README.md) - Documentação do painel
- Código comentado em cada módulo
- Testes como exemplos de uso

## 🤝 Contribuições

Este é um projeto educacional/proprietário.

Para melhorias:
1. Fork do repositório
2. Crie feature branch
3. Commit mudanças
4. Push e pull request

## ⚖️ Liability

**Este software é fornecido "AS IS" sem garantias.** 

O autor não é responsável por:
- Perdas financeiras
- Falhas de API
- Comportamento inesperado de estratégias
- Problemas de segurança por má configuração

Use por sua conta e risco.

## 📄 Licença

Proprietary - Uso permitido conforme contrato.

---

**Versão:** 0.1.0  
**Mantém:** Development  
**Última atualização:** Fevereiro 2025

## 🔗 Recursos Úteis

- [Binance API Docs](https://binance-docs.github.io/apidocs/)
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [React Docs](https://react.dev/)
- [Vite Docs](https://vitejs.dev/)
- [TypeScript Docs](https://www.typescriptlang.org/)

---

💡 **Dica:** Sempre comece com PAPER mode para validar tudo antes de LIVE.
