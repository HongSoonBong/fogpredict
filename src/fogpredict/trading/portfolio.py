"""Portfolio tracking and P&L calculation."""

from __future__ import annotations

from fogpredict.kis.client import KISClient
from fogpredict.kis.models import AccountSummary
from fogpredict.data.store import DataStore
from fogpredict.utils.logger import get_logger

log = get_logger(__name__)


class PortfolioTracker:
    """Queries account balance and persists snapshots."""

    def __init__(self, client: KISClient, store: DataStore, account_no: str) -> None:
        self.client = client
        self.store = store
        self.account_no = account_no
        self._last_summary: AccountSummary | None = None

    async def refresh(self) -> AccountSummary:
        """Fetch current account balance from KIS API."""
        summary = await self.client.get_balance(self.account_no)
        self._last_summary = summary
        log.info(
            "Portfolio refreshed",
            total_eval=summary.total_eval,
            pnl=summary.total_pnl,
            cash=summary.cash,
            holdings=len(summary.holdings),
        )
        return summary

    async def snapshot(self) -> None:
        """Take and persist a portfolio snapshot."""
        summary = await self.refresh()
        await self.store.save_portfolio_snapshot(summary)
        log.info("Portfolio snapshot saved")

    @property
    def last_summary(self) -> AccountSummary | None:
        return self._last_summary
