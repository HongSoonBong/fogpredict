"""Tests for the trading engine."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pandas as pd
import pytest

from fogpredict.strategy.base import Action, Signal
from fogpredict.trading.engine import TradingEngine
from fogpredict.trading.risk import RiskManager


@pytest.mark.asyncio
async def test_tick_hold_no_order():
    """Engine should not place orders when strategy signals HOLD."""
    client = MagicMock()
    store = AsyncMock()
    store.get_ohlcv.return_value = pd.DataFrame({
        "date": [f"2025010{i}" for i in range(1, 6)],
        "open": [100] * 5, "high": [102] * 5, "low": [98] * 5,
        "close": [101] * 5, "volume": [1000] * 5,
    })

    strategy = MagicMock()
    strategy.generate_signal.return_value = Signal(
        action=Action.HOLD, ticker="005930", reason="No signal"
    )

    risk = RiskManager()
    order_mgr = AsyncMock()

    engine = TradingEngine(
        client=client, store=store, strategy=strategy,
        risk=risk, order_mgr=order_mgr, tickers=["005930"],
    )

    await engine.tick()

    order_mgr.execute.assert_not_called()


@pytest.mark.asyncio
async def test_tick_buy_places_order():
    """Engine should place a BUY order when strategy says BUY and risk approves."""
    client = MagicMock()
    store = AsyncMock()
    store.get_ohlcv.return_value = pd.DataFrame({
        "date": [f"2025010{i}" for i in range(1, 6)],
        "open": [100] * 5, "high": [102] * 5, "low": [98] * 5,
        "close": [101] * 5, "volume": [1000] * 5,
    })

    strategy = MagicMock()
    strategy.generate_signal.return_value = Signal(
        action=Action.BUY, ticker="005930", confidence=0.8,
        reason="Test buy", suggested_qty=10,
    )

    risk = RiskManager()
    order_mgr = AsyncMock()

    engine = TradingEngine(
        client=client, store=store, strategy=strategy,
        risk=risk, order_mgr=order_mgr, tickers=["005930"],
    )

    await engine.tick()

    order_mgr.execute.assert_called_once()
    call_signal = order_mgr.execute.call_args[0][0]
    assert call_signal.action == Action.BUY
    assert call_signal.ticker == "005930"


@pytest.mark.asyncio
async def test_tick_risk_rejection():
    """Engine should not place order when risk check fails."""
    client = MagicMock()
    store = AsyncMock()
    store.get_ohlcv.return_value = pd.DataFrame({
        "date": [f"2025010{i}" for i in range(1, 6)],
        "open": [100] * 5, "high": [102] * 5, "low": [98] * 5,
        "close": [101] * 5, "volume": [1000] * 5,
    })

    strategy = MagicMock()
    strategy.generate_signal.return_value = Signal(
        action=Action.BUY, ticker="005930", confidence=0.8,
        reason="Test buy", suggested_qty=999,  # exceeds limit
    )

    risk = RiskManager(max_single_order_qty=10)
    order_mgr = AsyncMock()

    engine = TradingEngine(
        client=client, store=store, strategy=strategy,
        risk=risk, order_mgr=order_mgr, tickers=["005930"],
    )

    await engine.tick()

    order_mgr.execute.assert_not_called()
