"""Pre-trade risk checks and position sizing."""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    reason: str
    quantity: int = 0


class RiskManager:
    def __init__(
        self,
        *,
        max_position_value: float,
        max_total_exposure: float,
        max_open_positions: int,
        max_daily_loss: float,
        max_order_quantity: int,
    ) -> None:
        self.max_position_value = max_position_value
        self.max_total_exposure = max_total_exposure
        self.max_open_positions = max_open_positions
        self.max_daily_loss = max_daily_loss
        self.max_order_quantity = max_order_quantity

    def size_order(self, price: float, buying_power: float) -> int:
        if price <= 0:
            return 0
        affordable_value = min(
            self.max_position_value,
            max(0.0, buying_power),
        )
        return min(
            math.floor(affordable_value / price),
            self.max_order_quantity,
        )

    def validate_buy(
        self,
        *,
        price: float,
        quantity: int,
        current_exposure: float,
        open_positions: int,
        daily_pnl: float,
        buying_power: float,
        has_position: bool,
        has_open_order: bool,
    ) -> RiskDecision:
        if has_position:
            return RiskDecision(False, "Position already exists")
        if has_open_order:
            return RiskDecision(False, "Open order already exists")
        if daily_pnl <= -self.max_daily_loss:
            return RiskDecision(False, "Daily loss limit reached")
        if open_positions >= self.max_open_positions:
            return RiskDecision(False, "Maximum open positions reached")
        if quantity <= 0:
            return RiskDecision(False, "Calculated quantity is zero")
        if quantity > self.max_order_quantity:
            return RiskDecision(False, "Maximum order quantity exceeded")

        order_value = price * quantity
        if order_value > self.max_position_value:
            return RiskDecision(False, "Maximum position value exceeded")
        if current_exposure + order_value > self.max_total_exposure:
            return RiskDecision(False, "Maximum total exposure exceeded")
        if order_value > buying_power:
            return RiskDecision(False, "Insufficient buying power")

        return RiskDecision(True, "Order approved", quantity)

    def should_stop_or_take_profit(
        self,
        *,
        current_price: float,
        average_entry_price: float,
        stop_loss_pct: float,
        take_profit_pct: float,
    ) -> tuple[bool, str]:
        if average_entry_price <= 0:
            return False, ""

        return_pct = current_price / average_entry_price - 1
        if return_pct <= -stop_loss_pct:
            return True, f"Stop loss reached ({return_pct:.2%})"
        if return_pct >= take_profit_pct:
            return True, f"Take profit reached ({return_pct:.2%})"
        return False, ""
