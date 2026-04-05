"""SQLite data access layer for market data and trades."""

from __future__ import annotations

import json
from typing import Any

import aiosqlite
import pandas as pd

from fogpredict.kis.models import AccountSummary, OHLCV


class DataStore:
    """Async SQLite repository."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    async def save_ohlcv(self, records: list[OHLCV]) -> int:
        """Upsert OHLCV records. Returns number of rows affected."""
        if not records:
            return 0
        async with aiosqlite.connect(self.db_path) as db:
            await db.executemany(
                """INSERT OR REPLACE INTO ohlcv (ticker, date, open, high, low, close, volume)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [(r.ticker, r.date, r.open, r.high, r.low, r.close, r.volume) for r in records],
            )
            await db.commit()
        return len(records)

    async def get_ohlcv(
        self, ticker: str, start: str = "", end: str = "", limit: int = 200
    ) -> pd.DataFrame:
        """Load OHLCV data as a pandas DataFrame."""
        query = "SELECT date, open, high, low, close, volume FROM ohlcv WHERE ticker = ?"
        params: list[Any] = [ticker]
        if start:
            query += " AND date >= ?"
            params.append(start)
        if end:
            query += " AND date <= ?"
            params.append(end)
        query += " ORDER BY date DESC LIMIT ?"
        params.append(limit)

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(query, params)
            rows = await cursor.fetchall()

        if not rows:
            return pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"])

        df = pd.DataFrame([dict(r) for r in rows])
        df = df.sort_values("date").reset_index(drop=True)
        return df

    async def save_trade(
        self,
        ticker: str,
        side: str,
        qty: int,
        price: int,
        order_no: str = "",
        strategy: str = "",
        reason: str = "",
    ) -> None:
        """Record a completed trade."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """INSERT INTO trades (ticker, side, qty, price, order_no, strategy, reason)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (ticker, side, qty, price, order_no, strategy, reason),
            )
            await db.commit()

    async def get_trades(self, limit: int = 50) -> pd.DataFrame:
        """Load recent trades."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM trades ORDER BY created_at DESC LIMIT ?", (limit,)
            )
            rows = await cursor.fetchall()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame([dict(r) for r in rows])

    async def save_portfolio_snapshot(self, summary: AccountSummary) -> None:
        """Save a portfolio snapshot for historical tracking."""
        holdings_json = json.dumps(
            [h.model_dump() for h in summary.holdings], ensure_ascii=False
        )
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """INSERT INTO portfolio_snapshots (total_eval, total_pnl, cash, holdings_json)
                   VALUES (?, ?, ?, ?)""",
                (summary.total_eval, summary.total_pnl, summary.cash, holdings_json),
            )
            await db.commit()

    async def get_portfolio_history(self, limit: int = 90) -> pd.DataFrame:
        """Load portfolio snapshot history."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """SELECT total_eval, total_pnl, cash, created_at
                   FROM portfolio_snapshots ORDER BY created_at DESC LIMIT ?""",
                (limit,),
            )
            rows = await cursor.fetchall()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame([dict(r) for r in rows])
