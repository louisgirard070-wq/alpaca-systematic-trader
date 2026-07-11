"""Signal-to-order paper-trading engine."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from config.settings import Settings
from data.historical_data import MarketDataClient
from execution.broker import PaperBroker
from monitoring.event_store import EventStore
from risk.risk_manager import RiskManager
from strategy.indicators import add_indicators
from strategy.momentum_strategy import MomentumStrategy


logger = logging.getLogger(__name__)


def _float(value: Any) -> float:
    return float(Decimal(str(value)))


class TradingEngine:
    def __init__(
        self,
        settings: Settings,
        *,
        fast_ema: int | None = None,
        slow_ema: int | None = None,
        rsi_period: int | None = None,
        rsi_min: float | None = None,
        rsi_max: float | None = None,
        volume_period: int | None = None,
        max_position_value: float | None = None,
        max_total_exposure: float | None = None,
        max_open_positions: int | None = None,
        max_daily_loss: float | None = None,
        max_order_quantity: int | None = None,
        stop_loss_pct: float | None = None,
        take_profit_pct: float | None = None,
    ) -> None:
        self.settings = settings
        self.fast_ema = fast_ema or settings.fast_ema
        self.slow_ema = slow_ema or settings.slow_ema
        self.rsi_period = rsi_period or settings.rsi_period
        self.rsi_min = rsi_min if rsi_min is not None else settings.rsi_min
        self.rsi_max = rsi_max if rsi_max is not None else settings.rsi_max
        self.volume_period = volume_period or settings.volume_period
        self.stop_loss_pct = (
            stop_loss_pct
            if stop_loss_pct is not None
            else settings.stop_loss_pct
        )
        self.take_profit_pct = (
            take_profit_pct
            if take_profit_pct is not None
            else settings.take_profit_pct
        )

        self.market_data = MarketDataClient(settings)
        self.broker = PaperBroker(settings)
        self.store = EventStore()
        self.strategy = MomentumStrategy(self.rsi_min, self.rsi_max)
        self.risk = RiskManager(
            max_position_value=max_position_value
            or settings.max_position_value,
            max_total_exposure=max_total_exposure
            or settings.max_total_exposure,
            max_open_positions=max_open_positions
            or settings.max_open_positions,
            max_daily_loss=max_daily_loss or settings.max_daily_loss,
            max_order_quantity=max_order_quantity
            or settings.max_order_quantity,
        )

    def _account_state(self) -> dict[str, Any]:
        account = self.broker.get_account()
        positions = self.broker.get_positions()
        exposure = sum(abs(_float(p.market_value)) for p in positions)
        last_equity = _float(
            getattr(account, "last_equity", account.equity)
        )
        equity = _float(account.equity)
        return {
            "account": account,
            "positions": positions,
            "position_map": {
                str(position.symbol).upper(): position
                for position in positions
            },
            "exposure": exposure,
            "daily_pnl": equity - last_equity,
            "buying_power": _float(account.buying_power),
        }

    def run_symbol(self, symbol: str, state: dict[str, Any]) -> dict[str, Any]:
        symbol = symbol.upper()
        bars = self.market_data.get_recent_minute_bars(symbol)
        if bars.empty:
            result = {
                "symbol": symbol,
                "action": "NONE",
                "reason": "No minute bars returned",
            }
            logger.warning("%s", result)
            return result

        enriched = add_indicators(
            bars,
            fast_ema=self.fast_ema,
            slow_ema=self.slow_ema,
            rsi_period=self.rsi_period,
            volume_period=self.volume_period,
        )
        latest = enriched.iloc[-1]
        price = float(latest["close"])
        signal = self.strategy.generate_signal(enriched)
        position = state["position_map"].get(symbol)

        self.store.record_market_data(
            {
                "symbol": symbol,
                "price": price,
                "volume": float(latest["volume"]),
                "bar_timestamp": str(latest["timestamp"]),
            }
        )
        self.store.record_signal(
            {
                "symbol": symbol,
                "signal": signal.label,
                "signal_value": signal.value,
                "price": price,
                "reason": signal.reason,
            }
        )

        # Existing positions are checked for exits before new entries.
        if position is not None:
            entry_price = _float(position.avg_entry_price)
            risk_exit, risk_reason = self.risk.should_stop_or_take_profit(
                current_price=price,
                average_entry_price=entry_price,
                stop_loss_pct=self.stop_loss_pct,
                take_profit_pct=self.take_profit_pct,
            )
            if signal.value == -1 or risk_exit:
                reason = risk_reason or signal.reason
                if self.broker.has_open_order(symbol):
                    return {
                        "symbol": symbol,
                        "action": "HOLD",
                        "reason": "Exit order already open",
                    }
                order = self.broker.close_position(symbol)
                self.store.record_order(
                    {
                        "symbol": symbol,
                        "side": "SELL/CLOSE",
                        "quantity": getattr(order, "qty", position.qty),
                        "status": getattr(order, "status", "submitted"),
                        "order_id": getattr(order, "id", ""),
                        "reason": reason,
                    }
                )
                return {
                    "symbol": symbol,
                    "action": "CLOSE",
                    "reason": reason,
                }

            return {
                "symbol": symbol,
                "action": "HOLD",
                "reason": "Existing position remains within rules",
            }

        if signal.value != 1:
            return {
                "symbol": symbol,
                "action": "HOLD",
                "reason": signal.reason,
            }

        quantity = self.risk.size_order(price, state["buying_power"])
        decision = self.risk.validate_buy(
            price=price,
            quantity=quantity,
            current_exposure=state["exposure"],
            open_positions=len(state["positions"]),
            daily_pnl=state["daily_pnl"],
            buying_power=state["buying_power"],
            has_position=False,
            has_open_order=self.broker.has_open_order(symbol),
        )
        if not decision.approved:
            return {
                "symbol": symbol,
                "action": "REJECTED",
                "reason": decision.reason,
            }

        order = self.broker.submit_market_buy(symbol, decision.quantity)
        self.store.record_order(
            {
                "symbol": symbol,
                "side": "BUY",
                "quantity": decision.quantity,
                "status": getattr(order, "status", "submitted"),
                "order_id": getattr(order, "id", ""),
                "reason": signal.reason,
            }
        )
        # Keep the state conservative within this cycle.
        state["exposure"] += price * decision.quantity
        state["buying_power"] -= price * decision.quantity
        state["positions"].append(order)
        return {
            "symbol": symbol,
            "action": "BUY",
            "quantity": decision.quantity,
            "reason": signal.reason,
        }

    def run_cycle(self, symbols: list[str]) -> list[dict[str, Any]]:
        clock = self.broker.get_clock()
        if not clock.is_open:
            return [
                {
                    "symbol": symbol,
                    "action": "SKIPPED",
                    "reason": "US stock market is closed",
                }
                for symbol in symbols
            ]

        state = self._account_state()
        results = []
        for symbol in symbols:
            try:
                results.append(self.run_symbol(symbol, state))
            except Exception as exc:
                logger.exception("Cycle failed for %s", symbol)
                results.append(
                    {
                        "symbol": symbol,
                        "action": "ERROR",
                        "reason": str(exc),
                    }
                )
        logger.info(
            "Paper cycle completed at %s",
            datetime.now(timezone.utc).isoformat(),
        )
        return results
