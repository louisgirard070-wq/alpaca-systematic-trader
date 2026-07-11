import pandas as pd

from strategy.momentum_strategy import MomentumStrategy


def test_buy_signal():
    frame = pd.DataFrame(
        [
            {
                "close": 101.0,
                "ema_fast": 101.0,
                "ema_slow": 100.0,
                "rsi": 60.0,
                "volume": 2_000.0,
                "volume_ma": 1_000.0,
            }
        ]
    )
    signal = MomentumStrategy().generate_signal(frame)
    assert signal.value == 1
    assert signal.label == "BUY"


def test_exit_signal():
    frame = pd.DataFrame(
        [
            {
                "close": 99.0,
                "ema_fast": 99.0,
                "ema_slow": 100.0,
                "rsi": 40.0,
                "volume": 900.0,
                "volume_ma": 1_000.0,
            }
        ]
    )
    signal = MomentumStrategy().generate_signal(frame)
    assert signal.value == -1
    assert signal.label == "EXIT"


def test_hold_when_volume_filter_fails():
    frame = pd.DataFrame(
        [
            {
                "close": 101.0,
                "ema_fast": 101.0,
                "ema_slow": 100.0,
                "rsi": 60.0,
                "volume": 500.0,
                "volume_ma": 1_000.0,
            }
        ]
    )
    assert MomentumStrategy().generate_signal(frame).value == 0
