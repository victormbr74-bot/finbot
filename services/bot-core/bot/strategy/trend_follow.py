from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Signal:
    side: str
    reason: str


class TrendFollowStrategy:
    def __init__(self, lookback: int = 14) -> None:
        self.lookback = lookback

    def evaluate(self, prices: List[float], volatility_pct: float) -> Optional[Signal]:
        if len(prices) < self.lookback + 1:
            return None
        if volatility_pct <= 0:
            return None

        recent = prices[-self.lookback :]
        avg_price = sum(recent) / len(recent)
        latest = prices[-1]
        if latest > avg_price * 1.01:
            return Signal(side="BUY", reason="Tendência de alta com filtro de volatilidade")
        if latest < avg_price * 0.99:
            return Signal(side="SELL", reason="Tendência de baixa com filtro de volatilidade")
        return None
