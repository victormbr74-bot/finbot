"""Estratégia de Trend Following com filtro de volatilidade."""
from dataclasses import dataclass
from typing import Optional
from enum import Enum

from bot.brokers.base import BrokerClient, OrderSide, OrderType
from bot.utils.logger import StructuredLogger


class TrendDirection(str, Enum):
    """Direção da tendência."""
    UPTREND = "UPTREND"
    DOWNTREND = "DOWNTREND"
    SIDEWAYS = "SIDEWAYS"


@dataclass
class TrendSignal:
    """Sinal gerado pela estratégia."""
    symbol: str
    direction: TrendDirection
    strength: float  # 0.0 a 1.0
    atr_pct: float  # ATR como % do preço
    should_trade: bool
    reason: str


class TrendFollowStrategy:
    """
    Estratégia simples de trend following.
    
    - Usa média móvel simples para detectar tendência
    - Filtra por volatilidade (ATR)
    - Entrada é acumulativa (não pyramid)
    """
    
    def __init__(
        self,
        logger: Optional[StructuredLogger] = None,
        sma_period: int = 20,
        atr_period: int = 14,
        min_volatility: float = 0.5,
        max_volatility: float = 10.0
    ):
        """
        Inicializa estratégia.
        
        Args:
            sma_period: Período da média móvel simples
            atr_period: Período do ATR
            min_volatility: Volatilidade mínima para trade (%)
            max_volatility: Volatilidade máxima para trade (%)
        """
        self.logger = logger
        self.sma_period = sma_period
        self.atr_period = atr_period
        self.min_volatility = min_volatility
        self.max_volatility = max_volatility
        
        # Cache de preços para cálculo de indicadores
        self.price_cache = {}
    
    def analyze(
        self,
        symbol: str,
        current_price: float,
        price_history: list[float]  # Últimos N preços
    ) -> TrendSignal:
        """
        Analisa símbolo e retorna sinal.
        
        Args:
            symbol: Par (ex: BTCUSDT)
            current_price: Preço atual
            price_history: Últimos ~100 preços
        
        Returns:
            TrendSignal com análise e recomendação
        """
        
        if not price_history or len(price_history) < self.sma_period:
            return TrendSignal(
                symbol=symbol,
                direction=TrendDirection.SIDEWAYS,
                strength=0.0,
                atr_pct=0.0,
                should_trade=False,
                reason="Histórico insuficiente"
            )
        
        # Cálculo 1: Média Móvel Simples (SMA)
        sma = sum(price_history[-self.sma_period:]) / self.sma_period
        
        # Cálculo 2: ATR (Average True Range)
        atr = self._calculate_atr(price_history, self.atr_period)
        atr_pct = (atr / current_price) * 100
        
        # Cálculo 3: Tendência
        if current_price > sma * 1.01:  # 1% acima da SMA
            direction = TrendDirection.UPTREND
            strength = min(1.0, (current_price - sma) / (sma * 0.05))
        elif current_price < sma * 0.99:  # 1% abaixo da SMA
            direction = TrendDirection.DOWNTREND
            strength = min(1.0, (sma - current_price) / (sma * 0.05))
        else:
            direction = TrendDirection.SIDEWAYS
            strength = 0.0
        
        # Cálculo 4: Filtro de volatilidade
        volatility_ok = self.min_volatility <= atr_pct <= self.max_volatility
        
        # Cálculo 5: Decisão de trade
        should_trade = (
            direction != TrendDirection.SIDEWAYS and
            strength > 0.5 and
            volatility_ok
        )
        
        reason = ""
        if not volatility_ok:
            reason = f"Volatilidade fora do intervalo ({atr_pct:.2f}%)"
        elif strength <= 0.5:
            reason = "Tendência fraca"
        elif direction == TrendDirection.SIDEWAYS:
            reason = "Mercado lateral"
        else:
            reason = f"Sinal {'compra' if direction == TrendDirection.UPTREND else 'venda'}"
        
        if self.logger:
            self.logger.debug(
                f"Trend analyze: {symbol}",
                current_price=current_price,
                sma=sma,
                atr=atr,
                atr_pct=atr_pct,
                direction=direction.value,
                strength=strength,
                should_trade=should_trade
            )
        
        return TrendSignal(
            symbol=symbol,
            direction=direction,
            strength=strength,
            atr_pct=atr_pct,
            should_trade=should_trade,
            reason=reason
        )
    
    def _calculate_atr(self, prices: list[float], period: int) -> float:
        """Calcula Average True Range baseado em preços."""
        if len(prices) < period:
            return 0.0
        
        true_ranges = []
        for i in range(1, len(prices)):
            high = prices[i]
            low = prices[i-1]
            
            tr = max(
                high - low,                    # High - Low
                abs(high - prices[i]),         # |High - Close_prev|
                abs(low - prices[i])           # |Low - Close_prev|
            )
            true_ranges.append(tr)
        
        atr = sum(true_ranges[-period:]) / period
        return atr
    
    def get_order_side_for_signal(self, signal: TrendSignal) -> Optional[OrderSide]:
        """Converte sinal em lado da ordem."""
        if signal.direction == TrendDirection.UPTREND:
            return OrderSide.BUY
        elif signal.direction == TrendDirection.DOWNTREND:
            return OrderSide.SELL
        return None
