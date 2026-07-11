"""Live account and position tables for the dashboard."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import pandas as pd


def _float(value: Any) -> float:
    return float(Decimal(str(value)))


def account_metrics(account: Any) -> dict[str, float]:
    equity = _float(account.equity)
    last_equity = _float(getattr(account, "last_equity", account.equity))
    return {
        "Equity": equity,
        "Cash": _float(account.cash),
        "Buying Power": _float(account.buying_power),
        "Daily P&L": equity - last_equity,
    }


def positions_frame(positions: list[Any]) -> pd.DataFrame:
    rows = []
    for position in positions:
        rows.append(
            {
                "Symbol": position.symbol,
                "Quantity": _float(position.qty),
                "Entry Price": _float(position.avg_entry_price),
                "Current Price": _float(position.current_price),
                "Market Value": _float(position.market_value),
                "Unrealized P&L": _float(position.unrealized_pl),
                "Unrealized P&L %": _float(position.unrealized_plpc),
            }
        )
    return pd.DataFrame(rows)
