"""Pre-trade risk management checks."""

from __future__ import annotations

from fogpredict.strategy.base import Action, Signal
from fogpredict.utils.logger import get_logger

log = get_logger(__name__)


class RiskManager:
    """Validates orders against risk rules before execution."""

    def __init__(
        self,
        max_position_pct: float = 0.2,
        max_daily_loss: int = 500_000,
        max_open_orders: int = 5,
        max_single_order_qty: int = 100,
    ) -> None:
        self.max_position_pct = max_position_pct
        self.max_daily_loss = max_daily_loss
        self.max_open_orders = max_open_orders
        self.max_single_order_qty = max_single_order_qty
        self._daily_loss = 0
        self._open_orders = 0

    def approve(self, signal: Signal, portfolio_value: int = 0) -> bool:
        """Check if a signal passes risk rules."""
        if signal.action == Action.HOLD:
            return False

        if signal.suggested_qty > self.max_single_order_qty:
            log.warning(
                "Order qty exceeds limit",
                ticker=signal.ticker,
                qty=signal.suggested_qty,
                limit=self.max_single_order_qty,
            )
            return False

        if self._open_orders >= self.max_open_orders:
            log.warning("Max open orders reached", limit=self.max_open_orders)
            return False

        if self._daily_loss >= self.max_daily_loss:
            log.warning("Daily loss limit reached", loss=self._daily_loss)
            return False

        return True

    def record_loss(self, amount: int) -> None:
        self._daily_loss += amount

    def record_order_open(self) -> None:
        self._open_orders += 1

    def record_order_close(self) -> None:
        self._open_orders = max(0, self._open_orders - 1)

    def reset_daily(self) -> None:
        self._daily_loss = 0
        self._open_orders = 0
