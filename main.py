"""Command-line paper account and one-cycle runner."""

from __future__ import annotations

import argparse
import json

from config.settings import get_settings
from execution.broker import PaperBroker
from execution.trading_engine import TradingEngine
from monitoring.system_logger import configure_logging


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cycle",
        action="store_true",
        help="Run one paper-trading strategy cycle.",
    )
    parser.add_argument(
        "--symbols",
        default="AAPL,MSFT,GOOG,AMZN,NVDA",
    )
    args = parser.parse_args()

    configure_logging()
    settings = get_settings()

    if args.cycle:
        symbols = settings.normalize_symbols(args.symbols)
        engine = TradingEngine(settings)
        print(json.dumps(engine.run_cycle(symbols), indent=2, default=str))
        return 0

    broker = PaperBroker(settings)
    account = broker.get_account()
    clock = broker.get_clock()
    print("=" * 60)
    print("ALPACA PAPER CONNECTION SUCCESSFUL")
    print("=" * 60)
    print(f"Status:       {account.status}")
    print(f"Equity:       ${float(account.equity):,.2f}")
    print(f"Cash:         ${float(account.cash):,.2f}")
    print(f"Buying power: ${float(account.buying_power):,.2f}")
    print(f"Market open:  {clock.is_open}")
    print(f"Next open:    {clock.next_open}")
    print("=" * 60)
    print("No order was submitted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
