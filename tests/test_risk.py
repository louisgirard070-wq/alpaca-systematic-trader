from risk.risk_manager import RiskManager


def manager():
    return RiskManager(
        max_position_value=5_000,
        max_total_exposure=20_000,
        max_open_positions=5,
        max_daily_loss=500,
        max_order_quantity=100,
    )


def test_order_sizing():
    assert manager().size_order(price=200, buying_power=100_000) == 25


def test_reject_daily_loss_limit():
    decision = manager().validate_buy(
        price=100,
        quantity=10,
        current_exposure=0,
        open_positions=0,
        daily_pnl=-600,
        buying_power=10_000,
        has_position=False,
        has_open_order=False,
    )
    assert decision.approved is False
    assert "Daily loss" in decision.reason


def test_approve_valid_order():
    decision = manager().validate_buy(
        price=100,
        quantity=10,
        current_exposure=1_000,
        open_positions=1,
        daily_pnl=100,
        buying_power=10_000,
        has_position=False,
        has_open_order=False,
    )
    assert decision.approved is True


def test_stop_loss():
    should_exit, reason = manager().should_stop_or_take_profit(
        current_price=96,
        average_entry_price=100,
        stop_loss_pct=0.03,
        take_profit_pct=0.06,
    )
    assert should_exit is True
    assert "Stop loss" in reason
