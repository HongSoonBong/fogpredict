"""Moving Average Crossover strategy."""

from __future__ import annotations

import pandas as pd

from fogpredict.strategy.base import Action, Signal, Strategy


class MACrossStrategy(Strategy):
    """Dual moving average crossover strategy.

    Generates BUY when short MA crosses above long MA (golden cross),
    and SELL when short MA crosses below long MA (death cross).
    """

    name = "ma_cross"

    def __init__(self, short_window: int = 5, long_window: int = 20) -> None:
        self.short_window = short_window
        self.long_window = long_window

    def generate_signal(self, ticker: str, df: pd.DataFrame) -> Signal:
        if len(df) < self.long_window + 1:
            return Signal(
                action=Action.HOLD,
                ticker=ticker,
                reason=f"Insufficient data ({len(df)} < {self.long_window + 1})",
                strategy_name=self.name,
            )

        close = df["close"].astype(float)
        short_ma = close.rolling(window=self.short_window).mean()
        long_ma = close.rolling(window=self.long_window).mean()

        current_short = short_ma.iloc[-1]
        current_long = long_ma.iloc[-1]
        prev_short = short_ma.iloc[-2]
        prev_long = long_ma.iloc[-2]

        indicators = {
            f"sma_{self.short_window}": round(current_short, 2),
            f"sma_{self.long_window}": round(current_long, 2),
        }

        # Golden cross: short MA crosses above long MA
        if prev_short <= prev_long and current_short > current_long:
            return Signal(
                action=Action.BUY,
                ticker=ticker,
                confidence=min(abs(current_short - current_long) / current_long * 100, 1.0),
                reason=f"Golden cross: SMA{self.short_window} crossed above SMA{self.long_window}",
                strategy_name=self.name,
                indicators=indicators,
            )

        # Death cross: short MA crosses below long MA
        if prev_short >= prev_long and current_short < current_long:
            return Signal(
                action=Action.SELL,
                ticker=ticker,
                confidence=min(abs(current_long - current_short) / current_long * 100, 1.0),
                reason=f"Death cross: SMA{self.short_window} crossed below SMA{self.long_window}",
                strategy_name=self.name,
                indicators=indicators,
            )

        return Signal(
            action=Action.HOLD,
            ticker=ticker,
            reason="No crossover detected",
            strategy_name=self.name,
            indicators=indicators,
        )
