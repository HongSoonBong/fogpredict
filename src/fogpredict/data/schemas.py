"""SQLite table definitions and migration."""

from __future__ import annotations

import aiosqlite

TABLES = {
    "ohlcv": """
        CREATE TABLE IF NOT EXISTS ohlcv (
            ticker TEXT NOT NULL,
            date TEXT NOT NULL,
            open INTEGER NOT NULL,
            high INTEGER NOT NULL,
            low INTEGER NOT NULL,
            close INTEGER NOT NULL,
            volume INTEGER NOT NULL,
            PRIMARY KEY (ticker, date)
        )
    """,
    "trades": """
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            side TEXT NOT NULL,
            qty INTEGER NOT NULL,
            price INTEGER NOT NULL,
            order_no TEXT,
            status TEXT DEFAULT 'filled',
            strategy TEXT,
            reason TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """,
    "portfolio_snapshots": """
        CREATE TABLE IF NOT EXISTS portfolio_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            total_eval INTEGER NOT NULL,
            total_pnl REAL NOT NULL,
            cash INTEGER NOT NULL,
            holdings_json TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """,
}


async def init_db(db_path: str) -> None:
    """Create all tables if they don't exist."""
    async with aiosqlite.connect(db_path) as db:
        for table_name, ddl in TABLES.items():
            await db.execute(ddl)
        await db.commit()
