"""Market data collection orchestrator."""

from __future__ import annotations

from fogpredict.kis.client import KISClient
from fogpredict.data.store import DataStore
from fogpredict.utils.helpers import format_date, now_kst
from fogpredict.utils.logger import get_logger

log = get_logger(__name__)


class DataCollector:
    """Fetches market data from KIS API and stores it in SQLite."""

    def __init__(self, client: KISClient, store: DataStore) -> None:
        self.client = client
        self.store = store

    async def fetch_daily(self, ticker: str, start: str, end: str = "") -> int:
        """Fetch and store daily OHLCV data for a ticker."""
        if not end:
            end = format_date(now_kst())

        log.info("Fetching daily data", ticker=ticker, start=start, end=end)
        records = await self.client.get_daily_ohlcv(ticker, start, end)
        count = await self.store.save_ohlcv(records)
        log.info("Saved daily data", ticker=ticker, count=count)
        return count

    async def fetch_all(self, tickers: list[str], start: str, end: str = "") -> dict[str, int]:
        """Fetch daily data for all tickers in the watchlist."""
        results = {}
        for ticker in tickers:
            try:
                count = await self.fetch_daily(ticker, start, end)
                results[ticker] = count
            except Exception as e:
                log.error("Failed to fetch data", ticker=ticker, error=str(e))
                results[ticker] = 0
        return results
