"""Integração com Binance via REST API."""
import hashlib
import hmac
import time
from typing import Optional, List, Dict
from datetime import datetime
import requests

from bot.brokers.base import (
    BrokerClient, Order, Balance, OrderType, OrderSide, OrderStatus
)
from bot.utils.logger import StructuredLogger


class BinanceClient(BrokerClient):
    """Cliente REST da Binance."""
    
    BASE_URL = "https://api.binance.com"
    TEST_NET_URL = "https://testnet.binance.vision"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        logger: Optional[StructuredLogger] = None,
        testnet: bool = False
    ):
        """
        Inicializa cliente Binance.
        
        Args:
            api_key: Chave API
            api_secret: Secret API
            logger: Logger estruturado
            testnet: Usar testnet (útil para testes)
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet
        self.logger = logger
        self.base_url = self.TEST_NET_URL if testnet else self.BASE_URL
        self._session = requests.Session()
        self._last_error = None
    
    def _get_headers(self) -> Dict[str, str]:
        """Retorna headers com autenticação."""
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["X-MBX-APIKEY"] = self.api_key
        return headers
    
    def _sign_request(self, params: Dict) -> Dict:
        """Assina request com HMAC-SHA256 para endpoints privados."""
        if not self.api_secret:
            return params
        
        params["timestamp"] = int(time.time() * 1000)
        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        signature = hmac.new(
            self.api_secret.encode(),
            query_string.encode(),
            hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params
    
    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        is_private: bool = False
    ) -> Optional[Dict]:
        """Faz request para Binance API."""
        try:
            url = f"{self.base_url}{endpoint}"
            params = params or {}
            headers = self._get_headers()
            
            if is_private:
                params = self._sign_request(params)
            
            response = self._session.request(method, url, params=params, headers=headers, timeout=10)
            response.raise_for_status()
            return response.json()
        
        except Exception as e:
            error_msg = f"Erro na requisição {endpoint}: {str(e)}"
            self._last_error = error_msg
            if self.logger:
                self.logger.error(error_msg)
            return None
    
    def get_price(self, symbol: str) -> Optional[float]:
        """Retorna preço atual (público)."""
        result = self._request(
            "GET",
            "/api/v3/ticker/price",
            {"symbol": symbol},
            is_private=False
        )
        
        if result:
            return float(result.get("price", 0))
        return None
    
    def get_balance(self, asset: str) -> Optional[Balance]:
        """Retorna saldo (privado)."""
        result = self._request(
            "GET",
            "/api/v3/account",
            is_private=True
        )
        
        if not result or "balances" not in result:
            return None
        
        for b in result["balances"]:
            if b["asset"] == asset:
                return Balance(
                    asset=asset,
                    free=float(b["free"]),
                    locked=float(b["locked"])
                )
        
        # Ativo não encontrado, retorna saldo zero
        return Balance(asset=asset, free=0.0, locked=0.0)
    
    def get_open_orders(self, symbol: Optional[str] = None) -> List[Order]:
        """Retorna ordens abertas (privado)."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        
        result = self._request(
            "GET",
            "/api/v3/openOrders",
            params,
            is_private=True
        )
        
        if not result or not isinstance(result, list):
            return []
        
        orders = []
        for o in result:
            try:
                orders.append(self._parse_order(o))
            except Exception as e:
                if self.logger:
                    self.logger.warning(f"Erro ao parsear ordem: {str(e)}")
        
        return orders
    
    def place_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,
        order_type: OrderType = OrderType.MARKET,
        price: Optional[float] = None,
        **kwargs
    ) -> Optional[Order]:
        """Coloca ordem (privado)."""
        params = {
            "symbol": symbol,
            "side": side.value,
            "type": order_type.value,
            "quantity": quantity
        }
        
        if order_type == OrderType.LIMIT and price:
            params["price"] = price
            params["timeInForce"] = "GTC"
        
        if self.logger:
            self.logger.debug(
                "Placing order on Binance",
                symbol=symbol,
                side=side.value,
                quantity=quantity,
                price=price or "MARKET"
            )
        
        result = self._request(
            "POST",
            "/api/v3/order",
            params,
            is_private=True
        )
        
        if result:
            return self._parse_order(result)
        return None
    
    def cancel_order(self, symbol: str, order_id: str) -> bool:
        """Cancela ordem (privado)."""
        params = {"symbol": symbol, "orderId": order_id}
        
        result = self._request(
            "DELETE",
            "/api/v3/order",
            params,
            is_private=True
        )
        
        return result is not None
    
    def is_connected(self) -> bool:
        """Verifica conectividade com health check."""
        result = self._request(
            "GET",
            "/api/v3/ping",
            is_private=False
        )
        return result is not None
    
    def health_check(self) -> tuple[bool, str]:
        """Retorna (healthy, message)."""
        if not self.is_connected():
            msg = self._last_error or "Não conseguiu conectar à Binance"
            return False, msg
        return True, "Binance OK"
    
    def _parse_order(self, order_data: Dict) -> Order:
        """Converte response da API em objeto Order."""
        status_map = {
            "NEW": OrderStatus.PENDING,
            "PARTIALLY_FILLED": OrderStatus.PARTIAL,
            "FILLED": OrderStatus.FILLED,
            "CANCELED": OrderStatus.CANCELLED,
            "REJECTED": OrderStatus.REJECTED
        }
        
        return Order(
            order_id=str(order_data.get("orderId", "")),
            symbol=order_data.get("symbol", ""),
            side=OrderSide(order_data.get("side", "BUY")),
            quantity=float(order_data.get("origQty", 0)),
            price=float(order_data.get("price", 0)),
            order_type=OrderType(order_data.get("type", "MARKET")),
            status=status_map.get(order_data.get("status"), OrderStatus.PENDING),
            filled_qty=float(order_data.get("executedQty", 0)),
            average_price=float(order_data.get("cummulativeQuoteQty", 0)) / 
                         float(order_data.get("executedQty", 1))
                         if float(order_data.get("executedQty", 0)) > 0 else 0
        )
