"""Systematic long-only momentum strategy."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Signal:
    value: int
    label: str
    reason: str


class MomentumStrategy:
    def __init__(
        self,
        rsi_min: float = 45,
        rsi_max: float = 100,
    ) -> None:
        if not 0 <= rsi_min <= 100:
            raise ValueError("rsi_min must be between 0 and 100.")

        self.rsi_min = rsi_min

        # Kept for compatibility with the rest of the project.
        # The new strategy does not block entries when RSI is high.
        self.rsi_max = rsi_max

    def generate_signal(self, data: pd.DataFrame) -> Signal:
        required = {
            "close",
            "ema_fast",
            "ema_slow",
            "rsi",
            "rolling_high_20",
            "below_ema20_two_days",
        }

        missing = required.difference(data.columns)

        if missing:
            return Signal(
                0,
                "HOLD",
                f"Missing columns: {sorted(missing)}",
            )

        if len(data) < 2:
            return Signal(
                0,
                "HOLD",
                "Not enough data",
            )

        latest = data.iloc[-1]
        previous = data.iloc[-2]

        required_values = [
            latest["close"],
            latest["ema_fast"],
            latest["ema_slow"],
            latest["rsi"],
            latest["rolling_high_20"],
        ]

        if pd.isna(required_values).any():
            return Signal(
                0,
                "HOLD",
                "Indicators are not ready",
            )

        breakout_entry = (
            latest["close"]
            > latest["rolling_high_20"]
            and latest["ema_fast"]
            > latest["ema_slow"]
            and latest["close"]
            > latest["ema_slow"]
            and latest["rsi"] > 50
        )

        pullback_recovery = (
            latest["ema_fast"]
            > latest["ema_slow"]
            and previous["close"]
            <= previous["ema_fast"]
            and latest["close"]
            > latest["ema_fast"]
            and latest["rsi"] > 45
        )

        trend_exit = (
            bool(latest["below_ema20_two_days"])
            or latest["ema_fast"]
            < latest["ema_slow"]
        )

        if breakout_entry:
            return Signal(
                1,
                "BUY",
                "20-day breakout in an established uptrend",
            )

        if pullback_recovery:
            return Signal(
                1,
                "BUY",
                (
                    "Price recovered above EMA 20 "
                    "during an established uptrend"
                ),
            )

        if trend_exit:
            return Signal(
                -1,
                "EXIT",
                "Trend weakened below EMA 20 or EMA 50",
            )

        return Signal(
            0,
            "HOLD",
            "No breakout, recovery, or exit condition",
        )