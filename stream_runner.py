"""Run the optional Alpaca WebSocket bar logger."""

from __future__ import annotations

import logging

from config.settings import get_settings
from data.live_stream import LiveBarStream
from monitoring.event_store import EventStore
from monitoring.system_logger import configure_logging


configure_logging()
logger = logging.getLogger(__name__)
store = EventStore()


async def handle_bar(bar) -> None:
    store.record_market_data(
        {
            "symbol": bar.symbol,
            "price": bar.close,
            "volume": bar.volume,
            "bar_timestamp": str(bar.timestamp),
            "source": "websocket",
        }
    )
    logger.info(
        "LIVE BAR | %s | close=%s | volume=%s",
        bar.symbol,
        bar.close,
        bar.volume,
    )


def main() -> None:
    settings = get_settings()
    stream = LiveBarStream(settings, handle_bar)
    stream.subscribe(list(settings.default_symbols))
    stream.run()


if __name__ == "__main__":
    main()
