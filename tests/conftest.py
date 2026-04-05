"""Shared test fixtures."""

from __future__ import annotations

import pytest
import pandas as pd


@pytest.fixture
def sample_ohlcv_df() -> pd.DataFrame:
    """Sample OHLCV DataFrame with 30 rows for strategy testing."""
    # Simulated daily data with a clear uptrend followed by downtrend
    prices = [
        100, 102, 101, 103, 105, 104, 107, 110, 112, 115,
        118, 120, 119, 121, 123, 125, 124, 122, 120, 118,
        115, 113, 110, 108, 106, 105, 103, 101, 100, 98,
    ]
    data = {
        "date": [f"2025{i:04d}" for i in range(101, 131)],
        "open": [p - 1 for p in prices],
        "high": [p + 2 for p in prices],
        "low": [p - 2 for p in prices],
        "close": prices,
        "volume": [1000000 + i * 10000 for i in range(30)],
    }
    return pd.DataFrame(data)


@pytest.fixture
def golden_cross_df() -> pd.DataFrame:
    """DataFrame where short MA crosses above long MA at the end."""
    # Long downtrend then sharp uptick => golden cross
    prices = (
        [50] * 10 + [48, 46, 44, 42, 40, 38, 36, 35, 34, 33] +
        [35, 38, 42, 47, 53, 60]
    )
    data = {
        "date": [f"2025{i:04d}" for i in range(101, 101 + len(prices))],
        "open": [p - 1 for p in prices],
        "high": [p + 2 for p in prices],
        "low": [p - 2 for p in prices],
        "close": prices,
        "volume": [500000] * len(prices),
    }
    return pd.DataFrame(data)


@pytest.fixture
def death_cross_df() -> pd.DataFrame:
    """DataFrame where short MA crosses below long MA at the end."""
    # Steady uptrend for 25 bars, then drop so cross happens at last bar
    # SMA5 at i=27: 65.4, SMA20 at i=27: 65.1 (SMA5 > SMA20)
    # SMA5 at i=28: drops below SMA20 => death cross
    prices = (
        [50, 51, 52, 53, 54, 55, 56, 57, 58, 59,
         60, 61, 62, 63, 64, 65, 66, 67, 68, 69,
         70, 71, 72, 73, 74, 68, 60, 52, 44]
    )
    data = {
        "date": [f"2025{i:04d}" for i in range(101, 101 + len(prices))],
        "open": [p - 1 for p in prices],
        "high": [p + 2 for p in prices],
        "low": [p - 2 for p in prices],
        "close": prices,
        "volume": [500000] * len(prices),
    }
    return pd.DataFrame(data)
