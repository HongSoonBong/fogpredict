"""Tests for the order manager."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from fogpredict.kis.models import OrderResponse
from fogpredict.strategy.base import Action, Signal
from fogpredict.trading.order_manager import OrderManager


@pytest.mark.asyncio
async def test_execute_buy_order():
    """OrderManager should place a buy order for BUY signals."""
    client = AsyncMock()
    client.place_order.return_value = OrderResponse(
        success=True, order_no="ORD001", message="OK"
    )
    store = AsyncMock()

    mgr = OrderManager(client, store)
    signal = Signal(
        action=Action.BUY, ticker="005930", confidence=0.9,
        reason="Golden cross", suggested_qty=5, strategy_name="ma_cross",
    )

    resp = await mgr.execute(signal)

    assert resp is not None
    assert resp.success is True
    assert resp.order_no == "ORD001"
    client.place_order.assert_called_once()
    store.save_trade.assert_called_once()


@pytest.mark.asyncio
async def test_execute_hold_noop():
    """OrderManager should do nothing for HOLD signals."""
    client = AsyncMock()
    store = AsyncMock()

    mgr = OrderManager(client, store)
    signal = Signal(action=Action.HOLD, ticker="005930")

    resp = await mgr.execute(signal)

    assert resp is None
    client.place_order.assert_not_called()


@pytest.mark.asyncio
async def test_execute_failed_order():
    """OrderManager should handle failed orders gracefully."""
    client = AsyncMock()
    client.place_order.return_value = OrderResponse(
        success=False, message="Insufficient funds"
    )
    store = AsyncMock()

    mgr = OrderManager(client, store)
    signal = Signal(
        action=Action.BUY, ticker="005930", confidence=0.5,
        reason="Test", suggested_qty=1,
    )

    resp = await mgr.execute(signal)

    assert resp is not None
    assert resp.success is False
    store.save_trade.assert_not_called()
