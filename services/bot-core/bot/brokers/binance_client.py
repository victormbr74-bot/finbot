import hmac
import os
import time
from dataclasses import dataclass
from hashlib import sha256
from typing import Dict, List, Optional

import httpx


@dataclass
class OrderResult:
    order_id: str
    status: str
    executed_qty: float
    price: float
    pnl: float = 0.0


class BinanceClient:
    def __init__(self, api_key: Optional[str], api_secret: Optional[str], base_url: str, mode: str) -> None:
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.mode = mode
        self.paper_positions: Dict[str, float] = {}
        self.paper_cash = 10000.0

    def _sign(self, query: str) -> str:
        if not self.api_secret:
            raise ValueError("API secret não configurada")
        return hmac.new(self.api_secret.encode(), query.encode(), sha256).hexdigest()

    def _headers(self) -> Dict[str, str]:
        if not self.api_key:
            return {}
        return {"X-MBX-APIKEY": self.api_key}

    def get_price(self, symbol: str) -> float:
        url = f"{self.base_url}/api/v3/ticker/price"
        resp = httpx.get(url, params={"symbol": symbol}, timeout=10)
        resp.raise_for_status()
        return float(resp.json()["price"])

    def get_balance(self, asset: str) -> float:
        if self.mode == "PAPER":
            if asset == "USDT":
                return self.paper_cash
            return self.paper_positions.get(asset, 0.0)

        timestamp = int(time.time() * 1000)
        query = f"timestamp={timestamp}"
        signature = self._sign(query)
        url = f"{self.base_url}/api/v3/account"
        resp = httpx.get(url, params={"timestamp": timestamp, "signature": signature}, headers=self._headers(), timeout=10)
        resp.raise_for_status()
        balances = resp.json().get("balances", [])
        for item in balances:
            if item["asset"] == asset:
                return float(item["free"])
        return 0.0

    def get_open_orders(self) -> List[Dict[str, str]]:
        if self.mode == "PAPER":
            return []
        timestamp = int(time.time() * 1000)
        query = f"timestamp={timestamp}"
        signature = self._sign(query)
        url = f"{self.base_url}/api/v3/openOrders"
        resp = httpx.get(url, params={"timestamp": timestamp, "signature": signature}, headers=self._headers(), timeout=10)
        resp.raise_for_status()
        return resp.json()

    def place_order(self, symbol: str, side: str, qty: float, type: str = "LIMIT", price: Optional[float] = None) -> OrderResult:
        if self.mode == "PAPER":
            return self._paper_order(symbol, side, qty, price)

        timestamp = int(time.time() * 1000)
        payload = {
            "symbol": symbol,
            "side": side,
            "type": type,
            "quantity": qty,
            "timestamp": timestamp,
        }
        if price:
            payload["price"] = price
            payload["timeInForce"] = "GTC"
        query = "&".join(f"{k}={payload[k]}" for k in payload)
        payload["signature"] = self._sign(query)
        url = f"{self.base_url}/api/v3/order"
        resp = httpx.post(url, data=payload, headers=self._headers(), timeout=10)
        resp.raise_for_status()
        data = resp.json()
        executed_qty = float(data.get("executedQty", 0))
        price_val = float(data.get("price") or price or 0)
        return OrderResult(order_id=str(data.get("orderId")), status=data.get("status", ""), executed_qty=executed_qty, price=price_val)

    def _paper_order(self, symbol: str, side: str, qty: float, price: Optional[float]) -> OrderResult:
        fill_price = price or self.get_price(symbol)
        base_asset = symbol.replace("USDT", "")
        pnl = 0.0
        if side == "BUY":
            cost = qty * fill_price
            if cost > self.paper_cash:
                raise ValueError("Saldo insuficiente no modo PAPER")
            self.paper_cash -= cost
            self.paper_positions[base_asset] = self.paper_positions.get(base_asset, 0.0) + qty
        else:
            position = self.paper_positions.get(base_asset, 0.0)
            if qty > position:
                raise ValueError("Posição insuficiente no modo PAPER")
            self.paper_positions[base_asset] = position - qty
            proceeds = qty * fill_price
            self.paper_cash += proceeds
            pnl = proceeds * 0.001
        return OrderResult(order_id=f"PAPER-{int(time.time())}", status="FILLED", executed_qty=qty, price=fill_price, pnl=pnl)
