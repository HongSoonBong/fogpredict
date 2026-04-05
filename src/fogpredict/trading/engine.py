"""Core trading loop: data -> strategy -> risk -> order."""

from __future__ import annotations

import asyncio

from fogpredict.data.store import DataStore
from fogpredict.kis.client import KISClient
from fogpredict.strategy.base import Action, Strategy
from fogpredict.trading.order_manager import OrderManager
from fogpredict.trading.risk import RiskManager
from fogpredict.utils.helpers import is_market_open
from fogpredict.utils.logger import get_logger

log = get_logger(__name__)


class TradingEngine:
    """Orchestrates the trading cycle."""

    def __init__(
        self,
        client: KISClient,
        store: DataStore,
        strategy: Strategy,
        risk: RiskManager,
        order_mgr: OrderManager,
        tickers: list[str],
        interval: int = 60,
    ) -> None:
        self.client = client
        self.store = store
        self.strategy = strategy
        self.risk = risk
        self.order_mgr = order_mgr
        self.tickers = tickers
        self.interval = interval
        self._running = False

    async def tick(self) -> None:
        """Single trading iteration for all tickers."""
        for ticker in self.tickers:
            try:
                df = await self.store.get_ohlcv(ticker, limit=100)
                if df.empty:
                    log.debug("No data for ticker", ticker=ticker)
                    continue

                signal = self.strategy.generate_signal(ticker, df)
                log.info(
                    "Signal generated",
                    ticker=ticker,
                    action=signal.action.value,
                    confidence=signal.confidence,
                    reason=signal.reason,
                )

                if signal.action == Action.HOLD:
                    continue

                if not self.risk.approve(signal):
                    log.warning("Risk check rejected", ticker=ticker)
                    continue

                await self.order_mgr.execute(signal)
                self.risk.record_order_open()

            except Exception as e:
                log.error("Tick error", ticker=ticker, error=str(e))

    async def run(self) -> None:
        """Continuous trading loop during market hours."""
        self._running = True
        log.info("Trading engine started", tickers=self.tickers, interval=self.interval)

        while self._running:
            if is_market_open():
                await self.tick()
            else:
                log.debug("Market closed, waiting...")

            await asyncio.sleep(self.interval)

    def stop(self) -> None:
        """Stop the trading loop."""
        self._running = False
        log.info("Trading engine stopped")
