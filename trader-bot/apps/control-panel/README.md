# Control Panel - Painel de Controle

Interface web React + Vite + TypeScript para controlar o Trader Bot.

## 📋 Funcionalidades

- ✅ Formulário de configuração de sessão
- ✅ Checklist de segurança integrado
- ✅ Status em tempo real da sessão
- ✅ Console de logs ao vivo
- ✅ Kill switch (parada de emergência)
- ✅ Interface responsiva (desktop/mobile)

## 🚀 Início Rápido

### 1. Instalação

```bash
cd apps/control-panel

# Instalar dependências
npm install
```

### 2. Configuração

```bash
# Copiar arquivo de exemplo
cp .env.example .env

# Editar .env se necessário (padrão: localhost:8000)
```

### 3. Rodar em desenvolvimento

```bash
npm run dev

# Abre automaticamente em http://localhost:3000
```

### 4. Build para produção

```bash
npm run build

# Saída em dist/
```

## 🏗️ Estrutura

```
control-panel/
├── src/
│   ├── components/
│   │   ├── SessionForm.tsx      # Formulário de configuração
│   │   ├── SessionForm.css
│   │   ├── SessionStatus.tsx    # Exibição de status
│   │   ├── SessionStatus.css
│   │   ├── LogConsole.tsx       # Console de logs
│   │   └── LogConsole.css
│   ├── services/
│   │   └── botAPI.ts            # Cliente Axios da API
│   ├── App.tsx                  # Componente principal
│   ├── App.css
│   ├── main.tsx                 # Entry point
│   └── index.css
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
├── .env.example
└── README.md
```

## 🔗 API do Bot

O painel chama a API do bot-core em `localhost:8000` (configurável em `.env`):

### Endpoints utilizados

- `POST /session/start` - Inicia nova sessão
- `POST /session/stop` - Para sessão (kill switch)
- `GET /session/status` - Status atual
- `GET /logs/tail?lines=50` - Últimas linhas de log
- `GET /health` - Health check

## 💻 Componentes

### SessionForm
Formulário para configurar e iniciar nova sessão.

**Features:**
- Validação de todos os campos
- Checklist de segurança obrigatório
- Confirmação digitada ("CONFIRMO")
- Suporte a PAPER e LIVE modes
- Seleção de broker e estratégia

### SessionStatus
Exibição em tempo real do status da sessão.

**Mostra:**
- Status (RUNNING/STOPPED/ERROR)
- ID da sessão
- Tempo decorrido e restante
- Contagem de trades
- PnL (Profit & Loss)
- Perda acumulada
- Capacidade de fazer novos trades

### LogConsole
Console interativo com streaming de logs.

**Features:**
- Auto-scroll (pode desabilitar)
- Parsing de logs JSON
- Código de cores por nível
- Timestamps
- Botão para limpar

## 🔒 Segurança

1. **Client-side validation** - Valida checklist antes de enviar
2. **Confirmação digitada** - Exige "CONFIRMO" para prosseguir
3. **Sem armazenamento de secrets** - Não salva credenciais localmente
4. **HTTPS em produção** - Use HTTPS para comunicação com API

## ⚙️ Variáveis de Ambiente

```bash
# URL da API do bot-core
VITE_BOT_API_URL=http://localhost:8000

# Log level da aplicação
VITE_LOG_LEVEL=info
```

## 🧪 Testes

TypeScript com type-checking:

```bash
npm run type-check
```

Lint:

```bash
npm run lint
```

## 📱 Responsividade

A interface se adapta a diferentes tamanhos de tela:

- **Desktop** (>1024px): Layout 2 colunas (formulário + status/logs)
- **Tablet** (600-1024px): Layout responsivo
- **Mobile** (<600px): Layout empilhado

## 🚀 Deploy em Produção

### Docker

```bash
# Será incluído no docker-compose.yml da raiz
docker build -f Dockerfile.panel -t control-panel .
docker run -p 3000:80 control-panel
```

### Netlify

```bash
npm run build
# Deploy o diretório dist/
```

### Vercel

```bash
vercel deploy
```

## 📊 Performance

- Bundle size otimizado (React + Vite)
- Lazy loading de componentes
- HTTP polling configurável (2-5s)
- Logs cache limitado (50 linhas)

## 🔔 Notificações (Futura)

Possíveis melhorias:

- Webhooks WebSocket para logs em tempo real
- Notificações desktop
- Email alerts para eventos críticos
- SMS para kill switch automático

## 🐛 Troubleshooting

### Não conecta ao bot-core

```bash
# 1. Verificar se bot está rodando
curl http://localhost:8000/health

# 2. Verificar VITE_BOT_API_URL em .env
cat .env | grep VITE_BOT_API_URL

# 3. Verificar console do navegador (F12)
```

### Logs não atualizam

```bash
# 1. Verificar se sessão está ativa
curl http://localhost:8000/session/status

# 2. Aumentar frequency de poll (editar em LogConsole.tsx)
```

### Formulário não valida

Checklist obrigatória:
- ✅ Capital > 0
- ✅ Confirmação exata: "CONFIRMO" (case-insensitive)
- ✅ Pelo menos 1 ativo
- ✅ Máximo de trades > 0

## 📚 Documentação

- [README da raiz](../../README.md) - Instruções gerais
- [README do Bot Core](../bot-core/README.md) - API e funcionamento
- Código comentado nos componentes

## 📞 Suporte

Consulte:
- Telas de erro (mensagens detalhadas)
- Console do navegador (F12)
- Logs do bot-core via painel

---

**Versão:** 0.1.0  
**Última atualização:** Fevereiro 2025
