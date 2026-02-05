import os
from collections import deque
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from bot.brokers.binance_client import BinanceClient
from bot.session import SessionConfig, SessionManager
from bot.storage.sqlite_store import SQLiteStore

load_dotenv()

API_KEY = os.getenv("BINANCE_API_KEY")
API_SECRET = os.getenv("BINANCE_API_SECRET")
MODE = os.getenv("BOT_MODE", "PAPER").upper()
LOG_PATH = os.getenv("BOT_LOG_PATH", "./data/logs/bot.jsonl")
DB_PATH = os.getenv("BOT_DB_PATH", "./data/bot.db")
BASE_URL = os.getenv("BINANCE_BASE_URL", "https://api.binance.com")

app = FastAPI(title="Trader Bot Core", version="1.0.0")

store = SQLiteStore(DB_PATH)
manager: Optional[SessionManager] = None


class Checklist(BaseModel):
    capital_autorizado: float = Field(..., gt=0)
    max_perda_sessao_pct: float = Field(..., gt=0)
    max_perda_trade_pct: float = Field(..., gt=0)
    ativos_permitidos: List[str] = Field(..., min_length=1)
    limite_trades: int = Field(..., gt=0)
    duracao_minutos: int = Field(..., gt=0)
    max_slippage_pct: float = Field(..., gt=0)
    max_volatilidade_pct: float = Field(..., gt=0)
    confirmacao: str

    @field_validator("confirmacao")
    @classmethod
    def confirma(cls, value: str) -> str:
        if value.strip().upper() != "CONFIRMO":
            raise ValueError("Confirmação inválida. Digite CONFIRMO.")
        return value


class SessionRequest(BaseModel):
    mode: str = Field("PAPER")
    symbol: str
    checklist: Checklist


class SessionStatus(BaseModel):
    status: str
    started_at: Optional[float]
    ended_at: Optional[float]
    pnl: float
    trades: int
    reason: Optional[str]


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/session/start", response_model=SessionStatus)
async def start_session(payload: SessionRequest) -> SessionStatus:
    global manager
    mode = payload.mode.upper()
    if mode == "LIVE":
        if not API_KEY or not API_SECRET:
            raise HTTPException(status_code=400, detail="Chaves da Binance obrigatórias no modo LIVE")
        if payload.checklist.confirmacao.strip().upper() != "CONFIRMO":
            raise HTTPException(status_code=400, detail="Confirmação obrigatória para LIVE")

    config = SessionConfig(
        mode=mode,
        capital=payload.checklist.capital_autorizado,
        max_session_loss_pct=payload.checklist.max_perda_sessao_pct,
        max_trade_loss_pct=payload.checklist.max_perda_trade_pct,
        allowed_assets=payload.checklist.ativos_permitidos,
        max_trades=payload.checklist.limite_trades,
        duration_minutes=payload.checklist.duracao_minutos,
        max_slippage_pct=payload.checklist.max_slippage_pct,
        max_volatility_pct=payload.checklist.max_volatilidade_pct,
        symbol=payload.symbol,
    )
    broker = BinanceClient(API_KEY, API_SECRET, base_url=BASE_URL, mode=mode)
    manager = SessionManager(config=config, broker=broker, store=store, log_path=LOG_PATH)
    manager.start()
    state = manager.status()
    return SessionStatus(**state.__dict__)


@app.post("/session/stop", response_model=SessionStatus)
async def stop_session() -> SessionStatus:
    if not manager:
        raise HTTPException(status_code=404, detail="Nenhuma sessão ativa")
    manager.stop("Kill switch acionado")
    state = manager.status()
    return SessionStatus(**state.__dict__)


@app.get("/session/status", response_model=SessionStatus)
async def session_status() -> SessionStatus:
    if not manager:
        return SessionStatus(status="STOPPED", started_at=None, ended_at=None, pnl=0.0, trades=0, reason=None)
    state = manager.status()
    return SessionStatus(**state.__dict__)


@app.get("/logs/tail")
async def logs_tail(lines: int = 50) -> dict:
    if not os.path.exists(LOG_PATH):
        return {"lines": []}
    with open(LOG_PATH, "r", encoding="utf-8") as file:
        buffer = deque(file, maxlen=lines)
    return {"lines": [line.strip() for line in buffer]}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("bot.main:app", host="0.0.0.0", port=8000, reload=False)
