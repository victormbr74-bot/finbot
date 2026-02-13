from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class OrderResult:
    order_id: str
    status: str
    executed_qty: float
    price: float
    pnl: float = 0.0


class XPClient:
    def __init__(self, mode: str) -> None:
        self.mode = mode

    def get_price(self, symbol: str) -> float:
        raise NotImplementedError("Integração XP ainda não implementada")

    def place_order(self, symbol: str, side: str, qty: float, type: str = "LIMIT", price: Optional[float] = None) -> OrderResult:
        raise NotImplementedError("Integração XP ainda não implementada")

    def get_balance(self, asset: str) -> float:
        raise NotImplementedError("Integração XP ainda não implementada")

    def get_open_orders(self) -> List[Dict[str, str]]:
        raise NotImplementedError("Integração XP ainda não implementada")
