"""Testes para RiskManager e validação de checklist."""
import pytest
from datetime import datetime, timedelta

from bot.config import (
    SessionChecklistConfig, SessionConfig, SessionState, ExecutionMode, SessionStatus
)
from bot.risk_manager import RiskManager, StopReason
from bot.utils.logger import get_logger
from pathlib import Path


# Fixtures

@pytest.fixture
def logger():
    """Logger para testes."""
    return get_logger("test-bot", Path("./logs"))


@pytest.fixture
def risk_manager(logger):
    """Instância de RiskManager."""
    return RiskManager(logger)


@pytest.fixture
def valid_checklist():
    """Checklist válida."""
    return SessionChecklistConfig(
        authorized_capital=1000,
        max_session_loss_pct=5,
        max_trade_loss_pct=2,
        allowed_assets=["BTC", "ETH"],
        max_trades=10,
        session_duration_minutes=60,
        confirmation_text="CONFIRMO"
    )


@pytest.fixture
def valid_config(valid_checklist):
    """Configuração válida."""
    return SessionConfig(
        mode=ExecutionMode.PAPER,
        strategy="trend_follow",
        broker="binance",
        checklist=valid_checklist
    )


@pytest.fixture
def test_session(valid_config):
    """Sessão de teste."""
    session = SessionState(
        session_id="test-123",
        status=SessionStatus.RUNNING,
        config=valid_config,
        start_time=datetime.now()
    )
    return session


# ============================================================================
# Testes de Checklist
# ============================================================================

class TestChecklistValidation:
    """Testes de validação de checklist."""
    
    def test_valid_checklist(self, valid_checklist):
        """Checklist válida deve passar."""
        is_valid, errors = valid_checklist.validate()
        assert is_valid is True
        assert len(errors) == 0
    
    def test_invalid_capital(self, valid_checklist):
        """Capital negativo deve falhar."""
        valid_checklist.authorized_capital = -100
        is_valid, errors = valid_checklist.validate()
        assert is_valid is False
        assert len(errors) > 0
    
    def test_invalid_loss_pct(self, valid_checklist):
        """Perda > 100% deve falhar."""
        valid_checklist.max_session_loss_pct = 150
        is_valid, errors = valid_checklist.validate()
        assert is_valid is False
    
    def test_empty_assets(self, valid_checklist):
        """Sem ativos permitidos deve falhar."""
        valid_checklist.allowed_assets = []
        is_valid, errors = valid_checklist.validate()
        assert is_valid is False
    
    def test_invalid_confirmation(self, valid_checklist):
        """Confirmação errada deve falhar."""
        valid_checklist.confirmation_text = "CONFIRMAR"
        is_valid, errors = valid_checklist.validate()
        assert is_valid is False
    
    def test_confirmation_case_insensitive(self, valid_checklist):
        """Confirmação deve ser case-insensitive."""
        valid_checklist.confirmation_text = "confirmo"
        is_valid, errors = valid_checklist.validate()
        assert is_valid is True


# ============================================================================
# Testes de RiskManager
# ============================================================================

class TestRiskManagerSessionValidation:
    """Testes de validação de estado de sessão."""
    
    def test_session_max_loss_exceeded(self, risk_manager, test_session):
        """Deve parar quando atingir perda máxima."""
        test_session.current_loss = 100  # 10% de 1000
        test_session.config.checklist.max_session_loss_pct = 5  # Limite é 50
        
        analysis = risk_manager.validate_session_state(test_session)
        
        assert analysis.should_stop is True
        assert analysis.reason == StopReason.MAX_SESSION_LOSS_REACHED
    
    def test_session_max_trades_reached(self, risk_manager, test_session):
        """Deve parar quando atingir limite de trades."""
        test_session.trades_count = 10
        test_session.config.checklist.max_trades = 10
        
        analysis = risk_manager.validate_session_state(test_session)
        
        assert analysis.should_stop is True
        assert analysis.reason == StopReason.MAX_TRADES_REACHED
    
    def test_session_timeout(self, risk_manager, test_session):
        """Deve parar quando duração expirar."""
        # Define start_time 2 horas atrás
        test_session.start_time = datetime.now() - timedelta(hours=2)
        test_session.config.checklist.session_duration_minutes = 60
        
        analysis = risk_manager.validate_session_state(test_session)
        
        assert analysis.should_stop is True
        assert analysis.reason == StopReason.SESSION_TIMEOUT
    
    def test_session_can_continue(self, risk_manager, test_session):
        """Sessão saudável deve continuar."""
        test_session.current_loss = 10  # Bem abaixo do limit (50)
        test_session.trades_count = 2  # Bem abaixo do limite (10)
        test_session.start_time = datetime.now() - timedelta(minutes=10)
        
        analysis = risk_manager.validate_session_state(test_session)
        
        assert analysis.should_stop is False


class TestRiskManagerTradeValidation:
    """Testes de validação de entrada em trades."""
    
    def test_trade_slippage_exceeded(self, risk_manager, test_session):
        """Deve rejeitar trade com slippage acima do limite."""
        test_session.config.max_slippage_pct = 1.0
        
        analysis = risk_manager.validate_trade_entry(
            test_session,
            symbol="BTCUSDT",
            side="BUY",
            quantity=0.1,
            current_price=50000,
            estimated_slippage_pct=2.0  # Acima do limite
        )
        
        assert analysis.should_stop is False  # Não para sessão, apenas rejeita trade
        assert analysis.reason == StopReason.SLIPPAGE_EXCEEDED
    
    def test_trade_volatility_exceeded(self, risk_manager, test_session):
        """Deve rejeitar trade com volatilidade acima do limite."""
        test_session.config.max_volatility_atr_pct = 5.0
        
        analysis = risk_manager.validate_trade_entry(
            test_session,
            symbol="BTCUSDT",
            side="BUY",
            quantity=0.1,
            current_price=50000,
            atr_pct=15.0  # Acima do limite
        )
        
        assert analysis.reason == StopReason.VOLATILITY_EXCEEDED
    
    def test_trade_session_cannot_trade(self, risk_manager, test_session):
        """Deve rejeitar trade se sessão não pode fazer mais trades."""
        test_session.trades_count = 10
        test_session.config.checklist.max_trades = 10
        
        analysis = risk_manager.validate_trade_entry(
            test_session,
            symbol="BTCUSDT",
            side="BUY",
            quantity=0.1,
            current_price=50000
        )
        
        # Sessão está full, não pode fazer trade
        assert analysis.should_stop is False  # Validação apenas do trade
    
    def test_trade_valid(self, risk_manager, test_session):
        """Trade válido deve ser aceito."""
        test_session.config.max_slippage_pct = 2.0
        test_session.config.max_volatility_atr_pct = 10.0
        
        analysis = risk_manager.validate_trade_entry(
            test_session,
            symbol="BTCUSDT",
            side="BUY",
            quantity=0.1,
            current_price=50000,
            estimated_slippage_pct=0.5,
            atr_pct=2.0
        )
        
        assert analysis.reason is None


# ============================================================================
# Config
# ============================================================================

class TestConfigValidation:
    """Testes de validação de configuração."""
    
    def test_valid_config(self, valid_config):
        """Config válida deve passar."""
        is_valid, errors = valid_config.validate()
        assert is_valid is True
        assert len(errors) == 0
    
    def test_invalid_slippage(self, valid_config):
        """Slippage > 100% deve falhar."""
        valid_config.max_slippage_pct = 150
        is_valid, errors = valid_config.validate()
        assert is_valid is False
    
    def test_invalid_volatility(self, valid_config):
        """Volatilidade <= 0 deve falhar."""
        valid_config.max_volatility_atr_pct = -1
        is_valid, errors = valid_config.validate()
        assert is_valid is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
