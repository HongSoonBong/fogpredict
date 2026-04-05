"""RSI (Relative Strength Index) mean-reversion strategy."""

from __future__ import annotations

import pandas as pd

from fogpredict.strategy.base import Action, Signal, Strategy


def _compute_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Compute RSI using pandas (no external TA library needed)."""
    delta = close.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


class RSIStrategy(Strategy):
    """RSI-based mean-reversion strategy.

    Generates BUY when RSI drops below oversold threshold,
    and SELL when RSI rises above overbought threshold.
    """

    name = "rsi"

    def __init__(
        self, period: int = 14, overbought: float = 70, oversold: float = 30
    ) -> None:
        self.period = period
        self.overbought = overbought
        self.oversold = oversold

    def generate_signal(self, ticker: str, df: pd.DataFrame) -> Signal:
        if len(df) < self.period + 1:
            return Signal(
                action=Action.HOLD,
                ticker=ticker,
                reason=f"Insufficient data ({len(df)} < {self.period + 1})",
                strategy_name=self.name,
            )

        close = df["close"].astype(float)
        rsi = _compute_rsi(close, self.period)
        current_rsi = rsi.iloc[-1]

        indicators = {"rsi": round(current_rsi, 2)}

        if current_rsi <= self.oversold:
            confidence = (self.oversold - current_rsi) / self.oversold
            return Signal(
                action=Action.BUY,
                ticker=ticker,
                confidence=min(confidence, 1.0),
                reason=f"RSI oversold: {current_rsi:.1f} <= {self.oversold}",
                strategy_name=self.name,
                indicators=indicators,
            )

        if current_rsi >= self.overbought:
            confidence = (current_rsi - self.overbought) / (100 - self.overbought)
            return Signal(
                action=Action.SELL,
                ticker=ticker,
                confidence=min(confidence, 1.0),
                reason=f"RSI overbought: {current_rsi:.1f} >= {self.overbought}",
                strategy_name=self.name,
                indicators=indicators,
            )

        return Signal(
            action=Action.HOLD,
            ticker=ticker,
            reason=f"RSI neutral: {current_rsi:.1f}",
            strategy_name=self.name,
            indicators=indicators,
        )
