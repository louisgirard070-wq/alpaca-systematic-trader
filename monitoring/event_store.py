"""Small CSV event store used by the UI and trading engine."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
_LOCK = Lock()


class EventStore:
    def __init__(self) -> None:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        self.signal_file = RESULTS_DIR / "signals.csv"
        self.order_file = RESULTS_DIR / "orders.csv"
        self.data_file = RESULTS_DIR / "market_data.csv"

    @staticmethod
    def _append(path: Path, row: dict[str, Any]) -> None:
        record = dict(row)
        record.setdefault(
            "timestamp",
            datetime.now(timezone.utc).isoformat(),
        )
        frame = pd.DataFrame([record])
        with _LOCK:
            frame.to_csv(
                path,
                mode="a",
                header=not path.exists(),
                index=False,
            )

    def record_signal(self, row: dict[str, Any]) -> None:
        self._append(self.signal_file, row)

    def record_order(self, row: dict[str, Any]) -> None:
        self._append(self.order_file, row)

    def record_market_data(self, row: dict[str, Any]) -> None:
        self._append(self.data_file, row)

    @staticmethod
    def read_recent(path: Path, limit: int = 25) -> pd.DataFrame:
        if not path.exists():
            return pd.DataFrame()
        try:
            return pd.read_csv(path).tail(limit).iloc[::-1]
        except (pd.errors.EmptyDataError, OSError):
            return pd.DataFrame()

    def recent_signals(self, limit: int = 25) -> pd.DataFrame:
        return self.read_recent(self.signal_file, limit)

    def recent_orders(self, limit: int = 25) -> pd.DataFrame:
        return self.read_recent(self.order_file, limit)

    def recent_market_data(self, limit: int = 25) -> pd.DataFrame:
        return self.read_recent(self.data_file, limit)
