from dataclasses import dataclass
from typing import List, Optional


@dataclass
class RiskConfig:
    max_session_loss_pct: float
    max_trade_loss_pct: float
    max_trades: int
    max_slippage_pct: float
    max_volatility_pct: float


@dataclass
class RiskState:
    starting_capital: float
    realized_pnl: float = 0.0
    trades: int = 0


class RiskManager:
    def __init__(self, config: RiskConfig) -> None:
        self.config = config
        self.state = RiskState(starting_capital=0.0)
        self.stop_reasons: List[str] = []

    def start(self, starting_capital: float) -> None:
        self.state = RiskState(starting_capital=starting_capital)
        self.stop_reasons = []

    def record_trade(self, pnl: float) -> None:
        self.state.trades += 1
        self.state.realized_pnl += pnl

    def check(self, slippage_pct: float, volatility_pct: float) -> Optional[str]:
        if self.state.starting_capital <= 0:
            return None

        session_loss_pct = 0.0
        if self.state.realized_pnl < 0:
            session_loss_pct = abs(self.state.realized_pnl) / self.state.starting_capital * 100

        if session_loss_pct >= self.config.max_session_loss_pct:
            return "Perda máxima da sessão atingida"
        if self.state.trades >= self.config.max_trades:
            return "Número máximo de trades atingido"
        if slippage_pct >= self.config.max_slippage_pct:
            return "Slippage acima do limite"
        if volatility_pct >= self.config.max_volatility_pct:
            return "Volatilidade acima do limite"
        return None
