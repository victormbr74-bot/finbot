"""
Configurações e modelos do bot.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional
from datetime import datetime


class ExecutionMode(str, Enum):
    """Modo de execução do bot."""
    PAPER = "PAPER"    # ApenasSimulação
    LIVE = "LIVE"      # Execução com chaves reais


@dataclass
class SessionChecklistConfig:
    """Validação de segurança antes de iniciar sessão."""
    authorized_capital: float          # Capital autorizado (USDT ou equivalente)
    max_session_loss_pct: float        # Perda máxima da sessão (%)
    max_trade_loss_pct: float          # Perda máxima por trade (%)
    allowed_assets: List[str]          # Lista de ativos permitidos (ex: ["BTC", "ETH"])
    max_trades: int                    # Limite de trades
    session_duration_minutes: int       # Duração da sessão (minutos)
    confirmation_text: str = ""        # Texto de confirmação digitado (deve ser "CONFIRMO")

    def validate(self) -> tuple[bool, List[str]]:
        """Valida o checklist. Retorna (válido, lista de erros)."""
        errors = []
        
        if self.authorized_capital <= 0:
            errors.append("Capital autorizado deve ser > 0")
        if self.max_session_loss_pct <= 0 or self.max_session_loss_pct > 100:
            errors.append("Perda máxima da sessão deve estar entre 0 e 100%")
        if self.max_trade_loss_pct <= 0 or self.max_trade_loss_pct > 100:
            errors.append("Perda máxima por trade deve estar entre 0 e 100%")
        if not self.allowed_assets or len(self.allowed_assets) == 0:
            errors.append("Deve haver pelo menos 1 ativo permitido")
        if self.max_trades <= 0:
            errors.append("Máximo de trades deve ser > 0")
        if self.session_duration_minutes <= 0:
            errors.append("Duração da sessão deve ser > 0 minutos")
        if self.confirmation_text.upper() != "CONFIRMO":
            errors.append("Confirmação deve ser 'CONFIRMO' (case-insensitive)")
        
        return len(errors) == 0, errors


@dataclass
class SessionConfig:
    """Configuração completa de uma sessão."""
    mode: ExecutionMode
    strategy: str = "trend_follow"
    broker: str = "binance"  # "binance" ou "xp"
    checklist: SessionChecklistConfig = field(default_factory=lambda: SessionChecklistConfig(
        authorized_capital=1000,
        max_session_loss_pct=5,
        max_trade_loss_pct=2,
        allowed_assets=["BTC"],
        max_trades=10,
        session_duration_minutes=60
    ))
    
    # Parâmetros de risco
    max_slippage_pct: float = 2.0      # Slippage máximo estimado (%)
    max_volatility_atr_pct: float = 10.0  # ATR máximo como % do preço
    
    # Parâmetros da estratégia
    position_size_pct: float = 50.0    # Tamanho da posição como % do capital
    
    def validate(self) -> tuple[bool, List[str]]:
        """Valida configuração."""
        is_valid, checklist_errors = self.checklist.validate()
        
        errors = checklist_errors[:]
        
        if self.mode == ExecutionMode.LIVE:
            # Em LIVE, checklist é obrigatório
            if not is_valid:
                return False, errors
        
        if self.max_slippage_pct < 0 or self.max_slippage_pct > 100:
            errors.append("Slippage máximo deve estar entre 0 e 100%")
        if self.max_volatility_atr_pct <= 0:
            errors.append("Volatilidade máxima deve ser > 0")
        if self.position_size_pct <= 0 or self.position_size_pct > 100:
            errors.append("Tamanho da posição deve estar entre 0 e 100%")
        
        return len(errors) == 0, errors


class SessionStatus(str, Enum):
    """Estado da sessão."""
    IDLE = "IDLE"              # Parado
    RUNNING = "RUNNING"        # Ativo
    STOPPING = "STOPPING"      # Parando (kill switch ativado)
    STOPPED = "STOPPED"        # Parado normalmente
    ERROR = "ERROR"            # Erro


@dataclass
class SessionState:
    """Estado atual de uma sessão em execução."""
    session_id: str
    status: SessionStatus
    config: SessionConfig
    
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    
    trades_count: int = 0
    pnl: float = 0.0           # PnL em USDT
    pnl_pct: float = 0.0       # PnL em %
    current_loss: float = 0.0  # Perda acumulada
    
    last_updated: datetime = field(default_factory=datetime.now)
    last_error: Optional[str] = None
    
    @property
    def elapsed_minutes(self) -> float:
        """Minutos decorridos depuis o início."""
        if self.start_time is None:
            return 0
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds() / 60
    
    @property
    def remaining_minutes(self) -> float:
        """Minutos restantes até o fim da sessão."""
        total = self.config.checklist.session_duration_minutes
        elapsed = self.elapsed_minutes
        return max(0, total - elapsed)
    
    @property
    def can_trade(self) -> bool:
        """Indica se a sessão pode fazer novos trades."""
        return (
            self.status == SessionStatus.RUNNING and
            self.remaining_minutes > 0 and
            self.trades_count < self.config.checklist.max_trades and
            self.current_loss < (self.config.checklist.authorized_capital * 
                                 self.config.checklist.max_session_loss_pct / 100)
        )
