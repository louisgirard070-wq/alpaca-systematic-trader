"""Paper-only Alpaca broker adapter."""

from __future__ import annotations

import logging
from typing import Any

from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import GetOrdersRequest, MarketOrderRequest

from config.settings import Settings


logger = logging.getLogger(__name__)


class PaperBroker:
    def __init__(self, settings: Settings) -> None:
        settings.validate()
        if not settings.paper:
            raise RuntimeError("PaperBroker refuses live-trading mode.")

        self.client = TradingClient(
            settings.api_key,
            settings.secret_key,
            paper=True,
        )

    def get_account(self) -> Any:
        return self.client.get_account()

    def get_clock(self) -> Any:
        return self.client.get_clock()

    def get_positions(self) -> list[Any]:
        return list(self.client.get_all_positions())

    def get_open_orders(self) -> list[Any]:
        request = GetOrdersRequest(status=QueryOrderStatus.OPEN)
        return list(self.client.get_orders(filter=request))

    def has_open_order(self, symbol: str) -> bool:
        return any(
            str(order.symbol).upper() == symbol.upper()
            for order in self.get_open_orders()
        )

    def submit_market_buy(self, symbol: str, quantity: int) -> Any:
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        request = MarketOrderRequest(
            symbol=symbol,
            qty=quantity,
            side=OrderSide.BUY,
            time_in_force=TimeInForce.DAY,
            client_order_id=f"algo-buy-{symbol.lower()}",
        )
        order = self.client.submit_order(order_data=request)
        logger.info("Submitted paper BUY %s x %s", quantity, symbol)
        return order

    def close_position(self, symbol: str) -> Any:
        result = self.client.close_position(symbol)
        logger.info("Requested paper position close for %s", symbol)
        return result

    def cancel_all_orders(self) -> Any:
        return self.client.cancel_orders()

    def close_all_positions(self, cancel_orders: bool = True) -> Any:
        return self.client.close_all_positions(
            cancel_orders=cancel_orders,
        )
