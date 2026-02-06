"""
Serviço principal do bot - API HTTP com FastAPI.
"""
import os
import time
import threading
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from bot.config import (
    SessionConfig, SessionChecklistConfig, ExecutionMode, SessionStatus
)
from bot.session import SessionManager
from bot.brokers.binance_client import BinanceClient
from bot.brokers.xp_client import XPClient
from bot.storage.sqlite_store import SQLiteStore
from bot.utils.logger import get_logger


# Carrega .env
load_dotenv()

# Logger global
logger = get_logger("bot-api", Path("./logs"))

# Store global
store = SQLiteStore(Path("./data/bot.db"), logger)

# Gerenciador de sessão global
session_manager: Optional[SessionManager] = None
session_running = False


# ============================================================================
# Modelos Pydantic para API
# ============================================================================

class ChecklistRequest(BaseModel):
    """Dados de checklist de segurança."""
    authorized_capital: float
    max_session_loss_pct: float
    max_trade_loss_pct: float
    allowed_assets: list[str]
    max_trades: int
    session_duration_minutes: int
    confirmation_text: str


class SessionStartRequest(BaseModel):
    """Request para iniciar sessão."""
    mode: str = Field(..., description="PAPER ou LIVE")
    broker: str = Field(default="binance", description="binance ou xp")
    strategy: str = Field(default="trend_follow")
    checklist: ChecklistRequest


class SessionStatusResponse(BaseModel):
    """Response com status da sessão."""
    session_id: Optional[str] = None
    status: str
    mode: Optional[str] = None
    elapsed_minutes: Optional[float] = None
    remaining_minutes: Optional[float] = None
    trades: Optional[int] = None
    max_trades: Optional[int] = None
    pnl: Optional[float] = None
    pnl_pct: Optional[float] = None
    current_loss: Optional[float] = None
    can_trade: Optional[bool] = None
    last_error: Optional[str] = None


class LogTailResponse(BaseModel):
    """Response com tail de logs."""
    lines: list[str]
    count: int


class HealthResponse(BaseModel):
    """Response de health check."""
    status: str
    session_status: Optional[str] = None
    broker_connected: Optional[bool] = None


# ============================================================================
# Event handlers do FastAPI
# ============================================================================

async def startup_event():
    """Executado na inicialização da app."""
    logger.info("Bot API iniciando...")


async def shutdown_event():
    """Executado no shutdown da app."""
    logger.info("Bot API encerrando...")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Context manager do ciclo de vida da app."""
    # Startup
    await startup_event()
    yield
    # Shutdown
    await shutdown_event()


# ============================================================================
# Cria app FastAPI
# ============================================================================

app = FastAPI(
    title="Trader Bot API",
    description="API para controlar bot de trading semi-automático",
    version="0.1.0",
    lifespan=lifespan
)


# ============================================================================
# Endpoints
# ============================================================================

@app.post("/session/start")
async def start_session(request: SessionStartRequest):
    """
    Inicia nova sessão de trading.
    
    POST /session/start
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
    """
    global session_manager, session_running
    
    # Valida que nenhuma sessão está ativa
    if session_running:
        raise HTTPException(status_code=409, detail="Sessão já está em execução")
    
    try:
        # Cria configuração
        checklist = SessionChecklistConfig(
            authorized_capital=request.checklist.authorized_capital,
            max_session_loss_pct=request.checklist.max_session_loss_pct,
            max_trade_loss_pct=request.checklist.max_trade_loss_pct,
            allowed_assets=request.checklist.allowed_assets,
            max_trades=request.checklist.max_trades,
            session_duration_minutes=request.checklist.session_duration_minutes,
            confirmation_text=request.checklist.confirmation_text
        )
        
        # Valida checklist
        is_valid, errors = checklist.validate()
        if not is_valid:
            raise HTTPException(
                status_code=400,
                detail={"checklist_errors": errors}
            )
        
        config = SessionConfig(
            mode=ExecutionMode(request.mode),
            broker=request.broker,
            strategy=request.strategy,
            checklist=checklist
        )
        
        # Valida configuração completa
        is_valid, errors = config.validate()
        if not is_valid:
            raise HTTPException(
                status_code=400,
                detail={"config_errors": errors}
            )
        
        # Cria broker
        broker = None
        if request.broker == "binance":
            api_key = os.getenv("BINANCE_API_KEY")
            api_secret = os.getenv("BINANCE_API_SECRET")
            broker = BinanceClient(api_key, api_secret, logger)
        elif request.broker == "xp":
            api_key = os.getenv("XP_API_KEY")
            api_token = os.getenv("XP_API_TOKEN")
            broker = XPClient(api_key, api_token, logger)
        else:
            raise HTTPException(status_code=400, detail=f"Broker desconhecido: {request.broker}")
        
        # Cria gerenciador de sessão
        session_manager = SessionManager(config, broker, store, logger)
        session = session_manager.initialize_session(config)
        
        # Inicia sessão
        success = session_manager.start_session()
        if not success:
            raise HTTPException(status_code=500, detail="Falha ao iniciar sessão")
        
        session_running = True
        
        # Inicia loop de execução em thread background
        def run_session_loop():
            global session_running
            try:
                iteration = 0
                while session_running and not session_manager.should_stop():
                    iteration += 1
                    
                    # Executa iteração de trading
                    ok = session_manager.try_trade_iteration()
                    if not ok:
                        logger.error("Erro em iteração de trading")
                        break
                    
                    # Sleep para evitar throttling
                    time.sleep(1)
                    
                    # Persiste estado periodicamente (a cada 10 iterações)
                    if iteration % 10 == 0:
                        store.save_session(session_manager.session)
                
                # Finaliza
                session_manager.finalize_session("Loop encerrado")
            
            except Exception as e:
                logger.error(f"Erro no loop de sessão: {str(e)}")
                session_manager.session.last_error = str(e)
                session_manager.session.status = SessionStatus.ERROR
                store.save_session(session_manager.session)
            
            finally:
                session_running = False
        
        thread = threading.Thread(target=run_session_loop, daemon=True)
        thread.start()
        
        logger.info(
            "Sessão iniciada com sucesso",
            session_id=session.session_id,
            mode=request.mode
        )
        
        return {
            "success": True,
            "session_id": session.session_id,
            "message": "Sessão iniciada"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao iniciar sessão: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/session/stop")
async def stop_session():
    """
    Pára sessão atual (kill switch).
    
    POST /session/stop
    """
    global session_manager, session_running
    
    if not session_running or not session_manager:
        raise HTTPException(status_code=400, detail="Nenhuma sessão em execução")
    
    try:
        session_manager.stop_session("Kill switch acionado")
        session_running = False
        
        logger.info("Kill switch acionado")
        
        return {
            "success": True,
            "message": "Sessão parada"
        }
    
    except Exception as e:
        logger.error(f"Erro ao parar sessão: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/session/status", response_model=SessionStatusResponse)
async def get_session_status():
    """
    Retorna status atual da sessão.
    
    GET /session/status
    """
    global session_manager
    
    if not session_manager:
        return SessionStatusResponse(status="IDLE")
    
    status = session_manager.get_status()
    return SessionStatusResponse(**status)


@app.get("/logs/tail", response_model=LogTailResponse)
async def get_logs_tail(lines: int = 100):
    """
    Retorna últimas linhas de log.
    
    GET /logs/tail?lines=100
    """
    try:
        log_lines = logger.get_last_lines(lines)
        return LogTailResponse(lines=log_lines, count=len(log_lines))
    
    except Exception as e:
        logger.error(f"Erro ao obter logs: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check do serviço.
    
    GET /health
    """
    global session_manager
    
    session_status = None
    broker_connected = None
    
    if session_manager:
        try:
            session_status = session_manager.session.status.value if session_manager.session else None
            broker_connected = session_manager.broker.is_connected()
        except:
            pass
    
    return HealthResponse(
        status="OK",
        session_status=session_status,
        broker_connected=broker_connected
    )


# ============================================================================
# Entry point
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("BOT_API_PORT", 8000))
    host = os.getenv("BOT_API_HOST", "0.0.0.0")
    
    logger.info(f"Iniciando servidor em {host}:{port}")
    
    uvicorn.run(
        "bot.main:app",
        host=host,
        port=port,
        reload=False,
        log_level="info"
    )
