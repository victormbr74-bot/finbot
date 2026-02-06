# 🚀 Início Rápido - 5 Minutos

## Opção 1: Docker (Recomendado - Mais Fácil)

### Pré-requisitos
- Docker Desktop instalado

### Execute (em 2 comandos)

```bash
cd infra
docker-compose up
```

**Pronto!** Acesse:
- **Painel:** http://localhost:3000
- **API Bot:** http://localhost:8000

---

## Opção 2: Local (Desenvolvimento)

### Pré-requisitos
- Python 3.11+
- Node.js 18+

### Terminal 1 - Bot

```bash
cd services/bot-core
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt
python -m bot.main
```

Bot roda em: http://localhost:8000

### Terminal 2 - Painel

```bash
cd apps/control-panel
npm install
npm run dev
```

Painel roda em: http://localhost:3000

---

## 🎯 Seu Primeiro Trade

### 1. Abrir Painel
http://localhost:3000

### 2. Preencher Formulário

```
Modo: 📄 PAPER (mais seguro para começar)
Broker: Binance
Capital: 1000 USDT
Perda máxima/sessão: 5%
Perda máxima/trade: 2%
Ativos: BTC,ETH
Max trades: 10
Duração: 60 minutos
Confirmação: CONFIRMO
```

### 3. Iniciar
Clique "Iniciar Sessão"

### 4. Monitorar
- **Status:** Ver trades, PnL em tempo real
- **Logs:** Ver o que bot está fazendo
- **Kill Switch:** Parar em qualquer momento

---

## ⚠️ Regras de Ouro

### ✅ SEMPRE

1. **COMECE EM PAPER MODE**
   - Simula sem risco real
   - Valide estratégia 100% antes de LIVE

2. **MONITORE A SESSÃO**
   - Nunca deixe rodar desatendido
   - Pronto para kill switch

3. **CONFIGURE LIMITES DE RISCO**
   - Defina máximo que pode perder
   - Use capital que está disposto a perder

### ❌ NUNCA

1. **Não deixe chaves no git**
   ```bash
   # ❌ NUNCA
   git add .env  # Com valores reais
   
   # ✅ SEMPRE
   echo ".env" >> .gitignore
   ```

2. **Não pule leitura de documentação**
   - Leia README.md completo
   - Entenda cada parâmetro

3. **Não comece com muito capital**
   - Comece pequenininho
   - Aprenda com dinheiro pequeno

---

## 🔧 Configuração Rápida

### Criar arquivo .env (Bot)

```bash
cd services/bot-core
cp .env.example .env

# Editar .env (apenas em PAPER, não preencha chaves)
# Em LIVE, preencha:
# BINANCE_API_KEY=sua_chave
# BINANCE_API_SECRET=seu_secret
```

### Criar arquivo .env (Painel)

```bash
cd apps/control-panel
cp .env.example .env

# Editar .env se necessário
# Padrão: http://localhost:8000 (funciona)
```

---

## 📊 Entender a Interface

### Formulário (Esquerda)
- Configurar sessão
- Definir limites de risco
- Confirmar com "CONFIRMO"

### Status (Direita - Top)
- Tempo decorrido/restante
- Trades executados
- PnL (ganho/perda)
- Se pode fazer mais trades

### Logs (Direita - Bottom)
- Todos os eventos
- Timestamps
- Níveis (INFO, WARNING, ERROR)
- Auto-scroll

---

## 🐛 Se algo der Errado

### Bot não inicia

```bash
# Verificar Python
python --version  # Deve ser 3.11+

# Ver erro
python -m bot.main

# Ver logs
tail -f logs/bot-api.log
```

### Painel não conecta

```bash
# Verificar se bot está rodando
curl http://localhost:8000/health

# Verificar console (F12 no navegador)
```

### Sessão não começa

```bash
# Ver resposta da API
curl -X POST http://localhost:8000/session/start \
  -H "Content-Type: application/json" \
  -d '{...}'

# Ver últimas linhas de log
curl http://localhost:8000/logs/tail?lines=20
```

---

## 📚 Próximos Passos

1. ✅ Rodar em PAPER mode
2. ✅ Fazer alguns trades simulados
3. ✅ Entender os logs e status
4. ✅ Testar kill switch
5. ✅ Ler README.md completo
6. ✅ Ler SECURITY.md (importante!)
7. ✅ Só depois: considerar LIVE mode com capital pequeno

---

## 💡 Dicas

### Primeiro Trade Bem-Sucedido

```
Capital: $100 (pequeno para aprender)
Perda máxima: 10% = $10 (pode perder)
Max trades: 5 (poucos para controlar)
Duração: 30 minutos (rápido)
Ativos: BTC apenas (não spread risco)
```

### Modo PAPER é Seu Amigo

- Simula fills
- Calcula PnL (fictício)
- Sem risco real
- Testa lógica de risco
- Valida estratégia

### Quando Passar para LIVE

- [ ] Testei em PAPER 10+ vezes
- [ ] Entendi cada parâmetro
- [ ] Resultado consistente em PAPER
- [ ] Chaves API configuradas com read+trade (sem withdraw)
- [ ] Capital pequeno (ex: $100)
- [ ] Pronto para perder tudo (pior caso)

---

## 🆘 Precisa de Ajuda?

1. **Verificar README.md** - Documentação completa
2. **Ver logs** - Mensagens detalhadas de erro
3. **Testar API directly** - Com curl
4. **Console do navegador** - F12 para debug

---

**🎉 Pronto para começar? Execute:**

```bash
cd infra
docker-compose up
```

**⏱️ 5 minutos depois você tem um bot rodando!**

---

Lembre-se: **sempre comece em PAPER mode** 🚀
