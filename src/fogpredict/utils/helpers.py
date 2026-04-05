"""Date/time helpers and formatting utilities."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta


KST = timezone(timedelta(hours=9))


def now_kst() -> datetime:
    """Return current datetime in KST."""
    return datetime.now(KST)


def is_market_open(dt: datetime | None = None) -> bool:
    """Check if Korean stock market is open (09:00 - 15:30 KST, weekdays)."""
    dt = dt or now_kst()
    if dt.weekday() >= 5:  # Saturday=5, Sunday=6
        return False
    t = dt.time()
    from datetime import time
    return time(9, 0) <= t <= time(15, 30)


def format_date(dt: datetime | None = None) -> str:
    """Format datetime as YYYYMMDD string for KIS API."""
    dt = dt or now_kst()
    return dt.strftime("%Y%m%d")


def format_time(dt: datetime | None = None) -> str:
    """Format datetime as HHMMSS string for KIS API."""
    dt = dt or now_kst()
    return dt.strftime("%H%M%S")


def format_price(price: int | float) -> str:
    """Format price with comma separators."""
    return f"{int(price):,}"
