"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default

    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be true or false, not {value!r}.")


@dataclass(frozen=True)
class Settings:
    api_key: str
    secret_key: str
    paper: bool = True
    data_feed: str = "iex"

    default_symbols: tuple[str, ...] = (
        "AAPL",
        "MSFT",
        "GOOG",
        "AMZN",
        "NVDA",
    )

    fast_ema: int = 20
    slow_ema: int = 50
    rsi_period: int = 14
    rsi_min: float = 45.0
    rsi_max: float = 100.0
    volume_period: int = 20

    max_position_value: float = 5_000.0
    max_total_exposure: float = 20_000.0
    max_open_positions: int = 5
    max_daily_loss: float = 500.0
    max_order_quantity: int = 100
    stop_loss_pct: float = 0.03
    take_profit_pct: float = 0.06

    def validate(self) -> None:
        missing = []
        if not self.api_key:
            missing.append("ALPACA_API_KEY")
        if not self.secret_key:
            missing.append("ALPACA_SECRET_KEY")
        if missing:
            raise ValueError(
                "Missing environment variables: "
                + ", ".join(missing)
                + ". Copy .env.example to .env and add paper credentials."
            )
        if not self.paper:
            raise RuntimeError(
                "Live trading is disabled. ALPACA_PAPER must remain true."
            )

    @staticmethod
    def normalize_symbols(symbols: Sequence[str] | str) -> list[str]:
        if isinstance(symbols, str):
            symbols = symbols.split(",")
        cleaned = []
        for symbol in symbols:
            value = str(symbol).strip().upper()
            if value and value not in cleaned:
                cleaned.append(value)
        return cleaned


def get_settings() -> Settings:
    settings = Settings(
        api_key=os.getenv("ALPACA_API_KEY", "").strip(),
        secret_key=os.getenv("ALPACA_SECRET_KEY", "").strip(),
        paper=_env_bool("ALPACA_PAPER", True),
        data_feed=os.getenv("ALPACA_DATA_FEED", "iex").strip().lower(),
    )
    settings.validate()
    return settings
