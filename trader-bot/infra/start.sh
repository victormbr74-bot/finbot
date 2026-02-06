#!/usr/bin/env bash

# Script para iniciar o monorepo com Docker
# Uso: docker-compose up
# ou: ./start.sh

set -e

cd infra

echo "🚀 Iniciando Trader Bot com Docker..."
echo ""

# Verify Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker não encontrado. Instale Docker Desktop."
    exit 1
fi

# Verify docker-compose
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose não encontrado."
    exit 1
fi

echo "✅ Docker encontrado"
echo ""

# Create volumes directory if needed
mkdir -p volumes/bot-logs
mkdir -p volumes/bot-data

echo "📦 Iniciando containers..."
docker-compose up -d

echo ""
echo "✅ Containers iniciados!"
echo ""
echo "🌐 Acesse:"
echo "   Bot API: http://localhost:8000"
echo "   Painel: http://localhost:3000"
echo ""
echo "📊 Monitorar logs:"
echo "   Bot: docker-compose logs -f bot-core"
echo "   Painel: docker-compose logs -f control-panel"
echo ""
echo "🛑 Parar:"
echo "   docker-compose down"
echo ""
echo "⚠️ Lembre: Comece SEMPRE em PAPER mode!"
