"""Abstract strategy interface and signal types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum

import pandas as pd


class Action(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass
class Signal:
    action: Action
    ticker: str
    confidence: float = 0.0       # 0.0 - 1.0
    reason: str = ""
    suggested_qty: int = 0
    strategy_name: str = ""
    indicators: dict = field(default_factory=dict)


class Strategy(ABC):
    """Base class for all trading strategies."""

    name: str = "base"

    @abstractmethod
    def generate_signal(self, ticker: str, df: pd.DataFrame) -> Signal:
        """Given OHLCV DataFrame, produce a trading signal.

        Args:
            ticker: Stock ticker code (e.g., "005930")
            df: DataFrame with columns [date, open, high, low, close, volume],
                sorted by date ascending.

        Returns:
            Signal with action (BUY/SELL/HOLD), confidence, and reason.
        """
        ...
