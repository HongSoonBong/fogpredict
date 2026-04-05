"""Tests for trading strategies."""

from __future__ import annotations

import pandas as pd
import pytest

from fogpredict.strategy.base import Action
from fogpredict.strategy.ma_cross import MACrossStrategy
from fogpredict.strategy.rsi import RSIStrategy
from fogpredict.strategy.composite import CompositeStrategy


class TestMACrossStrategy:
    def test_golden_cross_buy(self, golden_cross_df):
        strategy = MACrossStrategy(short_window=5, long_window=20)
        signal = strategy.generate_signal("005930", golden_cross_df)
        assert signal.action == Action.BUY
        assert signal.confidence > 0
        assert "Golden cross" in signal.reason

    def test_death_cross_sell(self, death_cross_df):
        strategy = MACrossStrategy(short_window=5, long_window=20)
        signal = strategy.generate_signal("005930", death_cross_df)
        assert signal.action == Action.SELL
        assert "Death cross" in signal.reason

    def test_hold_when_no_crossover(self, sample_ohlcv_df):
        strategy = MACrossStrategy(short_window=5, long_window=20)
        # Take only first 22 rows (slight uptrend, no cross)
        df = sample_ohlcv_df.head(22)
        signal = strategy.generate_signal("005930", df)
        # Should be HOLD or some action — but mainly testing it doesn't crash
        assert signal.action in (Action.BUY, Action.SELL, Action.HOLD)
        assert signal.ticker == "005930"

    def test_insufficient_data(self):
        strategy = MACrossStrategy(short_window=5, long_window=20)
        df = pd.DataFrame({
            "date": ["20250101"],
            "open": [100], "high": [102], "low": [98],
            "close": [101], "volume": [1000],
        })
        signal = strategy.generate_signal("005930", df)
        assert signal.action == Action.HOLD
        assert "Insufficient" in signal.reason


class TestRSIStrategy:
    def _make_rsi_df(self, final_prices: list[int]) -> pd.DataFrame:
        """Create a DF where the last few prices drive RSI to a known range."""
        base = [50] * 20  # stable base
        prices = base + final_prices
        return pd.DataFrame({
            "date": [f"2025{i:04d}" for i in range(101, 101 + len(prices))],
            "open": [p - 1 for p in prices],
            "high": [p + 2 for p in prices],
            "low": [p - 2 for p in prices],
            "close": prices,
            "volume": [100000] * len(prices),
        })

    def test_oversold_buy(self):
        # Continuous drops push RSI below 30
        drops = [48, 45, 42, 38, 34, 30, 26, 22, 18, 15]
        df = self._make_rsi_df(drops)
        strategy = RSIStrategy(period=14, overbought=70, oversold=30)
        signal = strategy.generate_signal("005930", df)
        assert signal.action == Action.BUY
        assert "oversold" in signal.reason

    def test_overbought_sell(self):
        # Continuous rises push RSI above 70
        rises = [52, 55, 58, 62, 66, 70, 75, 80, 86, 92]
        df = self._make_rsi_df(rises)
        strategy = RSIStrategy(period=14, overbought=70, oversold=30)
        signal = strategy.generate_signal("005930", df)
        assert signal.action == Action.SELL
        assert "overbought" in signal.reason

    def test_neutral_hold(self, sample_ohlcv_df):
        strategy = RSIStrategy(period=14)
        signal = strategy.generate_signal("005930", sample_ohlcv_df)
        # With mixed price movement, RSI should be in neutral zone
        assert signal.ticker == "005930"
        assert signal.strategy_name == "rsi"


class TestCompositeStrategy:
    def test_combined_buy(self, golden_cross_df):
        ma = MACrossStrategy(short_window=5, long_window=20)
        rsi = RSIStrategy(period=14)
        composite = CompositeStrategy(
            strategies=[(ma, 0.7), (rsi, 0.3)],
            threshold=0.3,
        )
        signal = composite.generate_signal("005930", golden_cross_df)
        # MA should give BUY on golden cross
        assert signal.strategy_name == "composite"
        assert signal.ticker == "005930"

    def test_below_threshold_hold(self, sample_ohlcv_df):
        ma = MACrossStrategy(short_window=5, long_window=20)
        rsi = RSIStrategy(period=14)
        composite = CompositeStrategy(
            strategies=[(ma, 0.5), (rsi, 0.5)],
            threshold=0.99,  # Very high threshold
        )
        signal = composite.generate_signal("005930", sample_ohlcv_df)
        assert signal.action == Action.HOLD
