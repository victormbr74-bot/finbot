#!/usr/bin/env bash

# Script para iniciar o monorepo em ambiente local
# Uso: ./start-local.sh

set -e

echo "🚀 Iniciando Trader Bot Monorepo em local..."

# Cores para output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Verificar Prerequisites
echo -e "${YELLOW}📋 Verificando pré-requisitos...${NC}"

# Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 não encontrado. Instale Python 3.11+"
    exit 1
fi
echo -e "${GREEN}✅ Python 3 encontrado$(python3 --version)${NC}"

# Node
if ! command -v node &> /dev/null; then
    echo "❌ Node.js não encontrado. Instale Node.js 18+"
    exit 1
fi
echo -e "${GREEN}✅ Node.js encontrado ($(node --version))${NC}"

# Setup Bot Core
echo -e "${YELLOW}\n🤖 Preparando Bot Core...${NC}"
cd services/bot-core

if [ ! -d "venv" ]; then
    echo "Criando venv..."
    python3 -m venv venv
fi

# Ativar venv
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

echo "Instalando dependências Python..."
pip install -q -r requirements.txt

cd ../..

echo -e "${GREEN}✅ Bot Core pronto${NC}"

# Setup Control Panel
echo -e "${YELLOW}\n🎨 Preparando Control Panel...${NC}"
cd apps/control-panel

echo "Instalando dependências Node..."
npm install -q

cd ../..

echo -e "${GREEN}✅ Control Panel pronto${NC}"

# Criar diretórios
mkdir -p services/bot-core/logs
mkdir -p services/bot-core/data

echo -e "${GREEN}\n✅ Setup completo!${NC}"

echo -e "\n${YELLOW}📝 Próximos passos:${NC}"
echo ""
echo "Terminal 1 - Bot Core:"
echo "  cd services/bot-core"
echo "  source venv/bin/activate  # (ou venv\\Scripts\\activate no Windows)"
echo "  python -m bot.main"
echo ""
echo "Terminal 2 - Control Panel:"
echo "  cd apps/control-panel"
echo "  npm run dev"
echo ""
echo "Acesse:"
echo "  Bot API: http://localhost:8000"
echo "  Painel: http://localhost:3000"
echo ""
echo -e "${YELLOW}⚠️ Comece sempre em PAPER mode!${NC}"
