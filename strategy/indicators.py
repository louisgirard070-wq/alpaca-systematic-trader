"""Technical indicators implemented with pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd


def add_indicators(
    data: pd.DataFrame,
    *,
    fast_ema: int,
    slow_ema: int,
    rsi_period: int,
    volume_period: int,
    atr_period: int = 14,
) -> pd.DataFrame:
    if data.empty:
        return data.copy()

    frame = data.sort_values("timestamp").copy()
    close = frame["close"].astype(float)

    frame["ema_fast"] = close.ewm(
        span=fast_ema,
        adjust=False,
    ).mean()
    frame["ema_slow"] = close.ewm(
        span=slow_ema,
        adjust=False,
    ).mean()

    frame["rolling_high_20"] = (
    close.shift(1)
    .rolling(window=20)
    .max()
    )

    frame["above_ema20"] = close > frame["ema_fast"]

    frame["below_ema20_two_days"] = (
        (close < frame["ema_fast"])
        & (close.shift(1) < frame["ema_fast"].shift(1))
    )

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    average_gain = gain.ewm(
        alpha=1 / rsi_period,
        min_periods=rsi_period,
        adjust=False,
    ).mean()
    average_loss = loss.ewm(
        alpha=1 / rsi_period,
        min_periods=rsi_period,
        adjust=False,
    ).mean()

    rs = average_gain / average_loss.replace(0, np.nan)
    frame["rsi"] = 100 - (100 / (1 + rs))
    frame.loc[
        (average_loss == 0) & (average_gain > 0),
        "rsi",
    ] = 100
    frame.loc[
        (average_loss == 0) & (average_gain == 0),
        "rsi",
    ] = 50

    frame["volume_ma"] = (
        frame["volume"].astype(float)
        .rolling(volume_period)
        .mean()
    )

    previous_close = close.shift(1)
    true_range = pd.concat(
        [
            frame["high"].astype(float) - frame["low"].astype(float),
            (frame["high"].astype(float) - previous_close).abs(),
            (frame["low"].astype(float) - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    frame["atr"] = true_range.rolling(atr_period).mean()

    return frame
