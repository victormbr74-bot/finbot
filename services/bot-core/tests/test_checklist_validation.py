import pytest
from pydantic import ValidationError

from bot.main import Checklist


def test_checklist_requires_confirmacao():
    with pytest.raises(ValidationError):
        Checklist(
            capital_autorizado=1000,
            max_perda_sessao_pct=5,
            max_perda_trade_pct=1,
            ativos_permitidos=["BTCUSDT"],
            limite_trades=5,
            duracao_minutos=30,
            max_slippage_pct=0.5,
            max_volatilidade_pct=2.0,
            confirmacao="nao",
        )


def test_checklist_accepts_confirmacao():
    checklist = Checklist(
        capital_autorizado=1000,
        max_perda_sessao_pct=5,
        max_perda_trade_pct=1,
        ativos_permitidos=["BTCUSDT"],
        limite_trades=5,
        duracao_minutos=30,
        max_slippage_pct=0.5,
        max_volatilidade_pct=2.0,
        confirmacao="CONFIRMO",
    )
    assert checklist.confirmacao == "CONFIRMO"
