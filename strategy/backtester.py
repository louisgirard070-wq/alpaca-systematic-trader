"""Vectorized historical backtester and performance metrics."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from strategy.indicators import add_indicators
from strategy.momentum_strategy import MomentumStrategy


def _maximum_drawdown(equity: pd.Series) -> float:
    running_max = equity.cummax()
    drawdown = equity / running_max - 1
    return float(drawdown.min()) if not drawdown.empty else 0.0


def run_backtest(
    data: pd.DataFrame,
    *,
    fast_ema: int,
    slow_ema: int,
    rsi_period: int,
    rsi_min: float,
    rsi_max: float,
    volume_period: int,
    initial_cash: float = 100_000.0,
    transaction_cost_bps: float = 1.0,
) -> tuple[pd.DataFrame, dict[str, float]]:
    frame = add_indicators(
        data,
        fast_ema=fast_ema,
        slow_ema=slow_ema,
        rsi_period=rsi_period,
        volume_period=volume_period,
    )
    if frame.empty:
        return frame, {}

    strategy = MomentumStrategy(rsi_min, rsi_max)
    raw_signals = [
        strategy.generate_signal(frame.iloc[: index + 1]).value
        for index in range(len(frame))
    ]
    frame["raw_signal"] = raw_signals

    # Convert BUY/EXIT events into a persistent long-or-cash position.
    desired = pd.Series(np.nan, index=frame.index, dtype=float)
    desired.loc[frame["raw_signal"] == 1] = 1.0
    desired.loc[frame["raw_signal"] == -1] = 0.0
    frame["position"] = desired.ffill().fillna(0.0)

    frame["asset_return"] = frame["close"].pct_change().fillna(0.0)
    frame["trade_change"] = frame["position"].diff().abs().fillna(
        frame["position"].abs()
    )
    cost_rate = transaction_cost_bps / 10_000
    frame["strategy_return"] = (
        frame["position"].shift(1).fillna(0.0) * frame["asset_return"]
        - frame["trade_change"] * cost_rate
    )

    frame["equity"] = initial_cash * (
        1 + frame["strategy_return"]
    ).cumprod()
    frame["buy_hold_equity"] = initial_cash * (
        1 + frame["asset_return"]
    ).cumprod()

    periods = max(len(frame) - 1, 1)
    years = periods / 252
    total_return = frame["equity"].iloc[-1] / initial_cash - 1
    buy_hold_return = frame["buy_hold_equity"].iloc[-1] / initial_cash - 1
    cagr = (
        (frame["equity"].iloc[-1] / initial_cash) ** (1 / years) - 1
        if years > 0 and frame["equity"].iloc[-1] > 0
        else 0.0
    )
    volatility = frame["strategy_return"].std(ddof=0) * math.sqrt(252)
    mean_return = frame["strategy_return"].mean() * 252
    sharpe = mean_return / volatility if volatility > 0 else 0.0

    entries = (frame["position"].diff() == 1)
    exits = (frame["position"].diff() == -1)
    entry_indices = list(frame.index[entries])
    exit_indices = list(frame.index[exits])

    trade_returns = []
    exit_cursor = 0
    for entry_index in entry_indices:
        while exit_cursor < len(exit_indices) and exit_indices[exit_cursor] <= entry_index:
            exit_cursor += 1
        if exit_cursor < len(exit_indices):
            exit_index = exit_indices[exit_cursor]
        else:
            exit_index = frame.index[-1]
        entry_price = float(frame.loc[entry_index, "close"])
        exit_price = float(frame.loc[exit_index, "close"])
        trade_returns.append(exit_price / entry_price - 1)

    wins = sum(value > 0 for value in trade_returns)
    hit_rate = wins / len(trade_returns) if trade_returns else 0.0

    metrics = {
        "Initial Cash": initial_cash,
        "Final Equity": float(frame["equity"].iloc[-1]),
        "Total Return": float(total_return),
        "Buy & Hold Return": float(buy_hold_return),
        "CAGR": float(cagr),
        "Annualized Volatility": float(volatility),
        "Sharpe Ratio": float(sharpe),
        "Maximum Drawdown": _maximum_drawdown(frame["equity"]),
        "Trades": float(len(trade_returns)),
        "Hit Rate": float(hit_rate),
    }
    return frame, metrics
