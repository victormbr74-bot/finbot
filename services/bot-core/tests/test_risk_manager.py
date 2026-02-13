from bot.risk_manager import RiskConfig, RiskManager


def test_risk_manager_triggers_session_loss():
    config = RiskConfig(
        max_session_loss_pct=5.0,
        max_trade_loss_pct=2.0,
        max_trades=3,
        max_slippage_pct=1.0,
        max_volatility_pct=5.0,
    )
    manager = RiskManager(config)
    manager.start(starting_capital=1000)
    manager.record_trade(pnl=-60)
    reason = manager.check(slippage_pct=0.0, volatility_pct=0.0)
    assert reason == "Perda máxima da sessão atingida"


def test_risk_manager_triggers_trade_limit():
    config = RiskConfig(
        max_session_loss_pct=50.0,
        max_trade_loss_pct=2.0,
        max_trades=1,
        max_slippage_pct=1.0,
        max_volatility_pct=5.0,
    )
    manager = RiskManager(config)
    manager.start(starting_capital=1000)
    manager.record_trade(pnl=10)
    reason = manager.check(slippage_pct=0.0, volatility_pct=0.0)
    assert reason == "Número máximo de trades atingido"
