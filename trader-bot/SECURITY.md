# SEGURANÇA E BOAS PRÁTICAS

## 🔒 Checklist de Segurança

### Antes de Usar

- [ ] Li todo o README.md
- [ ] Entendo os riscos de trading
- [ ] Tenho suporte financeiro para perdas
- [ ] Testei em PAPER mode primeiro
- [ ] Validei a estratégia com dados históricos

### Credenciais e Secrets

- [ ] Nunca commito .env com valores reais
- [ ] Adiciono .env ao .gitignore
- [ ] Uso chaves de API com permissões mínimas
- [ ] Desabilito trading se não precisar em LIVE mode
- [ ] Roto credenciais periodicamente

### Execução

- [ ] Bot para automaticamente em caso de erro
- [ ] Kill switch funciona (testado)
- [ ] Monitoro logs em tempo real
- [ ] Defino limites de risco apropriados
- [ ] Não deixo rodar overnight sem monitoramento

### Infraestrutura

- [ ] Firewall bloqueia acesso não autorizado
- [ ] API do bot não exposta na internet
- [ ] HTTPS/SSL em produção
- [ ] Backups de banco de dados
- [ ] Logs rotacionados e mantidos

---

## 🛡️ Gestão de Credenciais

### ❌ NUNCA FAÇA

```bash
# Não exponha secrets em código
BINANCE_API_SECRET = "abc123def"

# Não commite .env com valores reais
git add .env  # ❌ ERRADO

# Não use em logs
logger.info(f"API KEY: {api_key}")  # ❌ ERRADO

# Não passe em URLs
https://bot.example.com?apikey=abc123  # ❌ ERRADO
```

### ✅ SEMPRE FAÇA

1. **Arquivo .env local**
```bash
# .env (não comitar)
BINANCE_API_KEY=xxx
BINANCE_API_SECRET=xxx

# .gitignore
.env
.env.local
```

2. **Variáveis de ambiente em container**
```bash
# docker-compose.yml
environment:
  BINANCE_API_KEY: ${BINANCE_API_KEY}  # Injetar do ambiente
```

3. **Secrets manager em produção**
```bash
# AWS Secrets Manager
# HashiCorp Vault
# Azure Key Vault
# Kubernetes Secrets
```

4. **Auditoria de logs (sem secrets)**
```bash
# ✅ OK - Log anônimo
logger.info("Order placed", symbol=symbol, quantity=qty)

# ❌ NÃO - Log com dados críticos
logger.info(f"API call: {api_key} {api_secret}")
```

---

## 💰 Gestão de Risco

### Tamanho da Posição

```python
# Risco máximo recomendado por trade: 1-2% do capital
authorized_capital = 1000  # USDT
max_loss_per_trade_pct = 2  # 2% = 20 USDT máximo por trade

# Tamanho da posição
position_size_pct = 50  # 50% do capital por operação
# Isso com stop loss de 2%, resulta em perda máxima de 10 USDT
```

### Limites por Sessão

```python
# Máximo de perda em uma sessão: 5% recomendado
max_session_loss_pct = 5  # 5% do capital = 50 USDT máximo por sessão

# Máximo de trades: Evita excesso de execuções
max_trades = 10

# Máximo de tempo: Reduz exposição prolongada
session_duration_minutes = 60
```

### Exemplo Conservador

```
Capital: $1,000
Max perda/sessão: 5% = $50
Max perda/trade: 2% = $20
Max trades: 10
Sessão: 60 minutos

Cenário worst-case:
- 10 trades de -2% = -$200 (mas para em -$50 = 2.5 trades)
- Proteção: dupla camada (trade + sessão)
```

---

## 🚨 Monitoramento

### Logs para Revisar

```bash
# Indicadores de problema
grep -i error logs/bot-api.log
grep -i warning logs/bot-api.log
grep -i "API" logs/bot-api.log
```

### Métricas Importantes

- **Taxa de sucesso de ordens** (filled/total)
- **PnL por trade** (ganho/perda)
- **Biggest loss** (maior perda em uma operação)
- **Winning ratio** (% de trades vencedores)
- **Max drawdown** (maior queda do pico)

### Alertas para Configurar

```bash
# Perda excepcional
if pnl < -1 * authorized_capital * 0.05:
    ALERT("Limite de perda acionado")

# API desconectada
if not broker.is_connected():
    ALERT("Broker desconectado - acione kill switch")

# Slippage anormalmente alto
if slippage > 10%:
    ALERT("Slippage excessivo - mercado ilíquido")
```

---

## 🔄 Recuperação de Falhas

### Casos Comuns

**Bot Crashes**
```bash
# Logs em ./logs/bot-api.log
# Recomece o container
docker-compose restart bot-core
```

**Perda de Conectividade**
```bash
# Bot pará automaticamente
# Nenhuma ordem aberta será perdida
# Reinicie conexão
docker-compose down && docker-compose up
```

**Trade Não Preenchido**
```bash
# Ordem fica aberta na Binance
# Cancele manualmente via Binance.com
# Sincronize estado com /session/stop
```

---

## 🧪 Validação Pré-Produção

### Checklist de Testes

- [ ] Sessão em PAPER mode com sucesso
- [ ] Kill switch funciona (responde em <1s)
- [ ] Logs são criados e rotacionados
- [ ] Status atualiza a cada 3s
- [ ] Painel conecta e desconecta gracefully
- [ ] Erro de API é capturado e logado
- [ ] Banco de dados persiste dados
- [ ] Docker-compose up/down sem perda de dados

### Testes Específicos

```bash
# Banco de dados
sqlite3 data/bot.db ".tables"  # Deve listar: sessions, orders, events

# API Health
curl http://localhost:8000/health

# Painel carrega
curl http://localhost:3000

# Session start/stop
curl -X POST http://localhost:8000/session/start ...
curl -X POST http://localhost:8000/session/stop
```

---

## 🌐 Deploy em Produção

### Pré-Deploy

1. **Backup completo**
   ```bash
   cp -r volumes/bot-data volumes/bot-data.backup-$(date +%Y%m%d)
   ```

2. **Teste em staging**
   ```bash
   # Testar mudanças em ambiente de staging primeiro
   # Com capital simulado ou pequeno
   ```

3. **Rollback plan**
   ```bash
   # Ter versão anterior pronta
   git tag -l  # Verificar tags
   git checkout v0.0.1  # Se necessário reverter
   ```

### Depois do Deploy

- [ ] Verificar logs (primeiras 24h frequentemente)
- [ ] Monitorar CPU/memória
- [ ] Teste kill switch
- [ ] Valide que dados salvam corretamente
- [ ] Configure alertas (email, SMS, etc)

---

## 📞 Contato e Suporte

Se encontrar problemas:

1. **Verificar logs**
   ```bash
   docker logs trader-bot-core | tail -100
   curl http://localhost:8000/logs/tail?lines=50
   ```

2. **Verificar conectividade**
   ```bash
   curl https://api.binance.com/api/v3/ping
   ```

3. **Reset de estado**
   ```bash
   # Parar sessão
   curl -X POST http://localhost:8000/session/stop
   
   # Reiniciar container
   docker-compose restart bot-core
   ```

---

## ⚠️ Aviso Final

**Trading é arriscado.** Este software:

- ❌ Não garante lucros
- ❌ Não é responsável por perdas
- ❌ Requer monitoramento ativo
- ❌ Funciona apenas com chaves/capital reais
- ✅ Fornece ferramentas, não garante resultados

**Use por sua conta e risco.**

---

Última atualização: Fevereiro 2025
