"""
Gerenciador de risco - Valida critérios de parada automática.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional
from datetime import datetime

from bot.config import SessionState, ExecutionMode
from bot.utils.logger import StructuredLogger


class StopReason(str, Enum):
    """Razão para parar a sessão."""
    MANUAL = "MANUAL"                          # Parada manual (kill switch)
    MAX_SESSION_LOSS_REACHED = "MAX_SESSION_LOSS_REACHED"
    MAX_TRADES_REACHED = "MAX_TRADES_REACHED"
    SLIPPAGE_EXCEEDED = "SLIPPAGE_EXCEEDED"
    VOLATILITY_EXCEEDED = "VOLATILITY_EXCEEDED"
    API_ERROR = "API_ERROR"
    SESSION_TIMEOUT = "SESSION_TIMEOUT"
    INSUFFICIENT_BALANCE = "INSUFFICIENT_BALANCE"


@dataclass
class RiskAnalysis:
    """Resultado da análise de risco."""
    should_stop: bool
    reason: Optional[StopReason] = None
    message: str = ""


class RiskManager:
    """Valida critérios de parada e risco."""
    
    def __init__(self, logger: StructuredLogger):
        self.logger = logger
    
    def validate_session_state(self, session: SessionState) -> RiskAnalysis:
        """
        Analisa se a sessão deve ser parada automáticamente.
        Retorna RiskAnalysis com indicação e motivo.
        """
        
        # Verificação 1: Perda máxima da sessão
        max_loss_allowed = (
            session.config.checklist.authorized_capital *
            session.config.checklist.max_session_loss_pct / 100
        )
        
        if session.current_loss >= max_loss_allowed:
            self.logger.warning(
                "Sessão parada: perda máxima atingida",
                current_loss=session.current_loss,
                max_loss=max_loss_allowed
            )
            return RiskAnalysis(
                should_stop=True,
                reason=StopReason.MAX_SESSION_LOSS_REACHED,
                message=f"Perda máxima atingida: {session.current_loss:.2f} USDT"
            )
        
        # Verificação 2: Número máximo de trades
        if session.trades_count >= session.config.checklist.max_trades:
            self.logger.info(
                "Sessão parada: limite de trades atingido",
                trades_count=session.trades_count
            )
            return RiskAnalysis(
                should_stop=True,
                reason=StopReason.MAX_TRADES_REACHED,
                message=f"Limite de trades atingido: {session.trades_count}"
            )
        
        # Verificação 3: Tempo de sessão expirou
        if session.remaining_minutes <= 0:
            self.logger.info(
                "Sessão parada: duração expirou",
                elapsed_minutes=session.elapsed_minutes
            )
            return RiskAnalysis(
                should_stop=True,
                reason=StopReason.SESSION_TIMEOUT,
                message="Duração da sessão expirada"
            )
        
        # Nenhum critério de parada acionado
        return RiskAnalysis(should_stop=False)
    
    def validate_trade_entry(
        self,
        session: SessionState,
        symbol: str,
        side: str,
        quantity: float,
        current_price: float,
        estimated_slippage_pct: float = 0.5,
        atr_pct: float = 1.0
    ) -> RiskAnalysis:
        """
        Valida se é seguro abrir um novo trade.
        
        Args:
            session: Estado da sessão
            symbol: Par (ex: BTCUSDT)
            side: BUY ou SELL
            quantity: Quantidade
            current_price: Preço atual
            estimated_slippage_pct: Slippage estimado
            atr_pct: ATR como % do preço
        
        Returns:
            RiskAnalysis indicando se deve executar ou não
        """
        
        # Verifica se a sessão pode fazer trades
        if not session.can_trade:
            return RiskAnalysis(
                should_stop=False,
                message="Sessão não pode fazer mais trades"
            )
        
        # Verificação 1: Slippage
        if estimated_slippage_pct > session.config.max_slippage_pct:
            self.logger.warning(
                "Trade rejeitado: slippage excessivo",
                symbol=symbol,
                estimated_slippage=estimated_slippage_pct,
                max_slippage=session.config.max_slippage_pct
            )
            return RiskAnalysis(
                should_stop=False,
                reason=StopReason.SLIPPAGE_EXCEEDED,
                message=f"Slippage {estimated_slippage_pct:.2f}% > {session.config.max_slippage_pct:.2f}%"
            )
        
        # Verificação 2: Volatilidade
        if atr_pct > session.config.max_volatility_atr_pct:
            self.logger.warning(
                "Trade rejeitado: volatilidade acima do limite",
                symbol=symbol,
                atr_pct=atr_pct,
                max_volatility=session.config.max_volatility_atr_pct
            )
            return RiskAnalysis(
                should_stop=False,
                reason=StopReason.VOLATILITY_EXCEEDED,
                message=f"Volatilidade {atr_pct:.2f}% > {session.config.max_volatility_atr_pct:.2f}%"
            )
        
        # Verificação 3: Posição válida
        estimated_loss_pct = session.config.checklist.max_trade_loss_pct
        if estimated_loss_pct > 100:
            return RiskAnalysis(
                should_stop=False,
                message="Parâmetro de risco por trade inválido"
            )
        
        self.logger.debug(
            "Trade validado",
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=current_price
        )
        
        return RiskAnalysis(should_stop=False)
    
    def check_api_health(
        self,
        is_connected: bool,
        last_api_error: Optional[str] = None
    ) -> RiskAnalysis:
        """
        Verifica se há problemas de conectividade/API.
        """
        if not is_connected and last_api_error:
            return RiskAnalysis(
                should_stop=True,
                reason=StopReason.API_ERROR,
                message=f"Erro de API: {last_api_error}"
            )
        
        return RiskAnalysis(should_stop=False)
