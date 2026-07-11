"""Optional WebSocket live bar stream.

The Streamlit dashboard uses safe periodic polling because it is easier to
start and stop. This class demonstrates Alpaca's real-time streaming API and
can be launched independently with `python stream_runner.py`.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from alpaca.data.enums import DataFeed
from alpaca.data.live import StockDataStream

from config.settings import Settings


logger = logging.getLogger(__name__)


class LiveBarStream:
    def __init__(
        self,
        settings: Settings,
        handler: Callable[..., Awaitable[None]],
    ) -> None:
        feed = DataFeed.IEX if settings.data_feed == "iex" else DataFeed.SIP
        self.stream = StockDataStream(
            settings.api_key,
            settings.secret_key,
            feed=feed,
        )
        self.handler = handler

    def subscribe(self, symbols: list[str]) -> None:
        self.stream.subscribe_bars(self.handler, *symbols)
        logger.info("Subscribed to live bars for %s", symbols)

    def run(self) -> None:
        logger.info("Starting Alpaca stock data stream.")
        self.stream.run()

    def stop(self) -> None:
        logger.info("Stopping Alpaca stock data stream.")
        self.stream.stop()
