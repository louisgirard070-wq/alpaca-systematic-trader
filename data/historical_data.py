"""Historical and latest stock data from Alpaca."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Iterable

import pandas as pd
from alpaca.data.enums import DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest, StockLatestBarRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

from config.settings import Settings


logger = logging.getLogger(__name__)


def _feed_from_name(name: str) -> DataFeed:
    mapping = {
        "iex": DataFeed.IEX,
        "sip": DataFeed.SIP,
        "boats": getattr(DataFeed, "BOATS", DataFeed.IEX),
        "overnight": getattr(DataFeed, "OVERNIGHT", DataFeed.IEX),
    }
    return mapping.get(name.lower(), DataFeed.IEX)


class MarketDataClient:
    def __init__(self, settings: Settings) -> None:
        self.client = StockHistoricalDataClient(
            settings.api_key,
            settings.secret_key,
        )
        self.feed = _feed_from_name(settings.data_feed)

    def get_bars(
        self,
        symbols: Iterable[str] | str,
        *,
        start: datetime,
        end: datetime | None = None,
        timeframe: TimeFrame | None = None,
    ) -> pd.DataFrame:
        symbol_list = (
            [symbols] if isinstance(symbols, str) else list(symbols)
        )
        request = StockBarsRequest(
            symbol_or_symbols=symbol_list,
            timeframe=timeframe or TimeFrame.Day,
            start=start,
            end=end or datetime.now(timezone.utc),
            feed=self.feed,
        )
        bars = self.client.get_stock_bars(request).df

        if bars.empty:
            return pd.DataFrame()

        frame = bars.reset_index()
        frame.columns = [str(col).lower() for col in frame.columns]
        return frame.sort_values(["symbol", "timestamp"]).reset_index(drop=True)

    def get_recent_minute_bars(
        self,
        symbol: str,
        *,
        lookback_days: int = 5,
        limit_minutes: int = 500,
    ) -> pd.DataFrame:
        frame = self.get_bars(
            symbol,
            start=datetime.now(timezone.utc) - timedelta(days=lookback_days),
            timeframe=TimeFrame(1, TimeFrameUnit.Minute),
        )
        if frame.empty:
            return frame
        return frame[frame["symbol"] == symbol].tail(limit_minutes).copy()

    def get_daily_bars(
        self,
        symbol: str,
        *,
        start: datetime,
        end: datetime | None = None,
    ) -> pd.DataFrame:
        frame = self.get_bars(
            symbol,
            start=start,
            end=end,
            timeframe=TimeFrame.Day,
        )
        if frame.empty:
            return frame
        return frame[frame["symbol"] == symbol].copy()

    def get_latest_bars(self, symbols: Iterable[str]) -> dict:
        symbol_list = list(symbols)
        request = StockLatestBarRequest(
            symbol_or_symbols=symbol_list,
            feed=self.feed,
        )
        return self.client.get_stock_latest_bar(request)
