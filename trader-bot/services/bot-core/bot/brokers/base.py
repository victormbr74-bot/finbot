"""Interfaces e abstrações para brokers."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional
from enum import Enum


class OrderType(str, Enum):
    """Tipos de ordem."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"


class OrderSide(str, Enum):
    """Lado da ordem."""
    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(str, Enum):
    """Status da ordem."""
    PENDING = "PENDING"
    FILLED = "FILLED"
    PARTIAL = "PARTIAL"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


@dataclass
class Order:
    """Representação de uma ordem."""
    order_id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    order_type: OrderType
    status: OrderStatus
    filled_qty: float = 0.0
    average_price: float = 0.0
    commissions: Dict[str, float] = None  # {asset: amount}


@dataclass
class Balance:
    """Saldo de um ativo."""
    asset: str
    free: float
    locked: float
    
    @property
    def total(self) -> float:
        """Total (free + locked)."""
        return self.free + self.locked


class BrokerClient(ABC):
    """Interface base para clientes de broker."""
    
    @abstractmethod
    def get_price(self, symbol: str) -> Optional[float]:
        """Retorna preço atual do symbol (ex: BTCUSDT)."""
        pass
    
    @abstractmethod
    def get_balance(self, asset: str) -> Optional[Balance]:
        """Retorna saldo de um ativo."""
        pass
    
    @abstractmethod
    def get_open_orders(self, symbol: Optional[str] = None) -> List[Order]:
        """Retorna ordens abertas."""
        pass
    
    @abstractmethod
    def place_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,
        order_type: OrderType = OrderType.MARKET,
        price: Optional[float] = None,
        **kwargs
    ) -> Optional[Order]:
        """Coloca uma ordem."""
        pass
    
    @abstractmethod
    def cancel_order(self, symbol: str, order_id: str) -> bool:
        """Cancela uma ordem."""
        pass
    
    @abstractmethod
    def is_connected(self) -> bool:
        """Verifica conectividade."""
        pass
    
    @abstractmethod
    def health_check(self) -> tuple[bool, str]:
        """Retorna (healthy, message)."""
        pass
