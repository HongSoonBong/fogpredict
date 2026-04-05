"""Translates strategy signals into KIS API orders."""

from __future__ import annotations

from fogpredict.kis.client import KISClient
from fogpredict.kis.models import OrderRequest, OrderResponse, OrderSide, OrderType
from fogpredict.data.store import DataStore
from fogpredict.strategy.base import Action, Signal
from fogpredict.utils.logger import get_logger

log = get_logger(__name__)


class OrderManager:
    """Manages order lifecycle: signal -> order -> confirmation."""

    def __init__(self, client: KISClient, store: DataStore) -> None:
        self.client = client
        self.store = store
        self._pending_orders: dict[str, OrderRequest] = {}

    async def execute(self, signal: Signal, price: int = 0) -> OrderResponse | None:
        """Convert a signal into an order and submit it."""
        if signal.action == Action.HOLD:
            return None

        side = OrderSide.BUY if signal.action == Action.BUY else OrderSide.SELL
        order_type = OrderType.MARKET if price == 0 else OrderType.LIMIT
        qty = signal.suggested_qty if signal.suggested_qty > 0 else 1

        req = OrderRequest(
            ticker=signal.ticker,
            side=side,
            qty=qty,
            price=price,
            order_type=order_type,
        )

        log.info(
            "Executing order",
            ticker=req.ticker,
            side=req.side.value,
            qty=req.qty,
            price=req.price,
            strategy=signal.strategy_name,
        )

        resp = await self.client.place_order(req)

        if resp.success:
            await self.store.save_trade(
                ticker=req.ticker,
                side=req.side.value,
                qty=req.qty,
                price=req.price,
                order_no=resp.order_no,
                strategy=signal.strategy_name,
                reason=signal.reason,
            )
            log.info("Order filled", order_no=resp.order_no)
        else:
            log.error("Order rejected", message=resp.message)

        return resp
