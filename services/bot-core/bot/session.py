import threading
import time
from dataclasses import dataclass, field
from typing import List, Optional

from bot.brokers.binance_client import BinanceClient
from bot.risk_manager import RiskConfig, RiskManager
from bot.strategy.trend_follow import TrendFollowStrategy
from bot.storage.sqlite_store import SQLiteStore
from bot.utils.logger import setup_logger


@dataclass
class SessionConfig:
    mode: str
    capital: float
    max_session_loss_pct: float
    max_trade_loss_pct: float
    allowed_assets: List[str]
    max_trades: int
    duration_minutes: int
    max_slippage_pct: float
    max_volatility_pct: float
    symbol: str


@dataclass
class SessionState:
    status: str = "STOPPED"
    started_at: Optional[float] = None
    ended_at: Optional[float] = None
    pnl: float = 0.0
    trades: int = 0
    reason: Optional[str] = None


class SessionManager:
    def __init__(self, config: SessionConfig, broker: BinanceClient, store: SQLiteStore, log_path: str) -> None:
        self.config = config
        self.broker = broker
        self.store = store
        self.logger = setup_logger(log_path)
        self.risk_manager = RiskManager(
            RiskConfig(
                max_session_loss_pct=config.max_session_loss_pct,
                max_trade_loss_pct=config.max_trade_loss_pct,
                max_trades=config.max_trades,
                max_slippage_pct=config.max_slippage_pct,
                max_volatility_pct=config.max_volatility_pct,
            )
        )
        self.strategy = TrendFollowStrategy()
        self.state = SessionState()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._prices: List[float] = []
        self._session_id: Optional[int] = None

    def start(self) -> None:
        if self.state.status == "RUNNING":
            raise RuntimeError("Sessão já está rodando")
        self._stop_event.clear()
        self.state = SessionState(status="RUNNING", started_at=time.time())
        self.risk_manager.start(self.config.capital)
        self._session_id = self.store.start_session(self.config.capital)
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self.logger.info("Sessão iniciada")

    def stop(self, reason: str) -> None:
        if self.state.status != "RUNNING":
            return
        self.state.status = "STOPPED"
        self.state.ended_at = time.time()
        self.state.reason = reason
        self._stop_event.set()
        if self._session_id:
            self.store.end_session(self._session_id, self.state.pnl)
        self.logger.info(f"Sessão encerrada: {reason}")

    def _run_loop(self) -> None:
        end_time = time.time() + self.config.duration_minutes * 60
        while not self._stop_event.is_set():
            if time.time() >= end_time:
                self.stop("Tempo da sessão encerrou")
                break

            try:
                price = self.broker.get_price(self.config.symbol)
            except Exception as exc:
                self.stop(f"Falha de API: {exc}")
                break

            self._prices.append(price)
            if len(self._prices) > 50:
                self._prices.pop(0)

            volatility_pct = self._estimate_volatility()
            slippage_pct = self._estimate_slippage()
            reason = self.risk_manager.check(slippage_pct=slippage_pct, volatility_pct=volatility_pct)
            if reason:
                self.stop(reason)
                break

            signal = self.strategy.evaluate(self._prices, volatility_pct)
            if signal and self.state.trades < self.config.max_trades:
                try:
                    order = self.broker.place_order(self.config.symbol, signal.side, qty=0.01, price=price)
                except Exception as exc:
                    self.stop(f"Falha ao enviar ordem: {exc}")
                    break
                self.state.trades += 1
                self.state.pnl += order.pnl
                self.risk_manager.record_trade(order.pnl)
                if self._session_id:
                    self.store.record_order(self._session_id, self.config.symbol, signal.side, order.executed_qty, order.price, order.pnl)
                self.logger.info(f"Ordem executada: {signal.side} {order.executed_qty} a {order.price}")

            time.sleep(2)

    def _estimate_volatility(self) -> float:
        if len(self._prices) < 2:
            return 0.0
        recent = self._prices[-10:]
        min_price = min(recent)
        max_price = max(recent)
        if min_price == 0:
            return 0.0
        return (max_price - min_price) / min_price * 100

    def _estimate_slippage(self) -> float:
        return 0.05

    def status(self) -> SessionState:
        return self.state
