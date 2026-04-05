"""Composite strategy that combines multiple signal sources."""

from __future__ import annotations

import pandas as pd

from fogpredict.strategy.base import Action, Signal, Strategy


class CompositeStrategy(Strategy):
    """Aggregates signals from multiple strategies using weighted voting.

    Each strategy's signal is weighted. If the weighted consensus
    exceeds the threshold, a BUY or SELL signal is generated.
    """

    name = "composite"

    def __init__(
        self,
        strategies: list[tuple[Strategy, float]],
        threshold: float = 0.5,
    ) -> None:
        """
        Args:
            strategies: List of (strategy, weight) tuples.
            threshold: Minimum weighted confidence to trigger action.
        """
        self.strategies = strategies
        self.threshold = threshold
        total_weight = sum(w for _, w in strategies)
        # Normalize weights
        self._weights = [(s, w / total_weight) for s, w in strategies]

    def generate_signal(self, ticker: str, df: pd.DataFrame) -> Signal:
        buy_score = 0.0
        sell_score = 0.0
        reasons = []
        all_indicators: dict = {}

        for strategy, weight in self._weights:
            sig = strategy.generate_signal(ticker, df)
            all_indicators.update(sig.indicators)

            if sig.action == Action.BUY:
                buy_score += weight * sig.confidence
                reasons.append(f"[{strategy.name}] {sig.reason}")
            elif sig.action == Action.SELL:
                sell_score += weight * sig.confidence
                reasons.append(f"[{strategy.name}] {sig.reason}")

        if buy_score >= self.threshold and buy_score > sell_score:
            return Signal(
                action=Action.BUY,
                ticker=ticker,
                confidence=buy_score,
                reason=" | ".join(reasons),
                strategy_name=self.name,
                indicators=all_indicators,
            )

        if sell_score >= self.threshold and sell_score > buy_score:
            return Signal(
                action=Action.SELL,
                ticker=ticker,
                confidence=sell_score,
                reason=" | ".join(reasons),
                strategy_name=self.name,
                indicators=all_indicators,
            )

        return Signal(
            action=Action.HOLD,
            ticker=ticker,
            confidence=max(buy_score, sell_score),
            reason="Below threshold" if reasons else "No signals",
            strategy_name=self.name,
            indicators=all_indicators,
        )
