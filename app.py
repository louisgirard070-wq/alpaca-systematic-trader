"""Streamlit dashboard for backtesting and Alpaca paper trading."""

from __future__ import annotations

from datetime import date, datetime, time, timezone
import logging

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_autorefresh import st_autorefresh

from config.settings import get_settings
from data.historical_data import MarketDataClient
from execution.broker import PaperBroker
from execution.trading_engine import TradingEngine
from monitoring.event_store import EventStore
from monitoring.performance import account_metrics, positions_frame
from monitoring.system_logger import configure_logging
from strategy.backtester import run_backtest


configure_logging()
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="Alpaca Systematic Trader",
    page_icon="📈",
    layout="wide",
)

st.title("Alpaca Systematic Trader")
st.caption(
    "Systematic strategy, historical backtest, and Alpaca paper trading only."
)

try:
    settings = get_settings()
except Exception as exc:
    st.error(str(exc))
    st.stop()

mode = st.sidebar.radio("Mode", ["Backtest", "Paper Trading"])
symbols_text = st.sidebar.text_input(
    "Ticker universe",
    value=",".join(settings.default_symbols),
)
symbols = settings.normalize_symbols(symbols_text)

st.sidebar.subheader("Strategy parameters")
fast_ema = st.sidebar.number_input("Fast EMA", 2, 100, settings.fast_ema)
slow_ema = st.sidebar.number_input("Slow EMA", 3, 250, settings.slow_ema)
rsi_period = st.sidebar.number_input(
    "RSI period", 2, 100, settings.rsi_period
)
rsi_min = st.sidebar.number_input(
    "RSI minimum", 0.0, 100.0, settings.rsi_min
)
rsi_max = st.sidebar.number_input(
    "RSI maximum (not used by current strategy)",
    0.0,
    100.0,
    settings.rsi_max,
)
volume_period = st.sidebar.number_input(
    "Volume average period", 2, 100, settings.volume_period
)

if fast_ema >= slow_ema:
    st.sidebar.error("Fast EMA must be less than slow EMA.")
    st.stop()
if rsi_min >= rsi_max:
    st.sidebar.error("RSI minimum must be less than RSI maximum.")
    st.stop()

store = EventStore()

if mode == "Backtest":
    symbol = st.selectbox(
        "Backtest symbol",
        symbols or list(settings.default_symbols),
    )
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input(
            "Start date",
            value=date.today().replace(year=date.today().year - 3),
        )
    with col2:
        end_date = st.date_input("End date", value=date.today())

    transaction_cost_bps = st.number_input(
        "Estimated transaction cost (basis points per position change)",
        min_value=0.0,
        max_value=100.0,
        value=1.0,
        step=0.5,
    )

    if st.button("Run backtest", type="primary"):
        try:
            client = MarketDataClient(settings)
            start = datetime.combine(
                start_date,
                time.min,
                tzinfo=timezone.utc,
            )
            end = datetime.combine(
                end_date,
                time.max,
                tzinfo=timezone.utc,
            )
            with st.spinner("Downloading historical Alpaca bars..."):
                data = client.get_daily_bars(
                    symbol,
                    start=start,
                    end=end,
                )
                results, metrics = run_backtest(
                    data,
                    fast_ema=int(fast_ema),
                    slow_ema=int(slow_ema),
                    rsi_period=int(rsi_period),
                    rsi_min=float(rsi_min),
                    rsi_max=float(rsi_max),
                    volume_period=int(volume_period),
                    transaction_cost_bps=float(transaction_cost_bps),
                )

            if results.empty:
                st.warning("No historical bars were returned.")
            else:
                metric_columns = st.columns(5)
                metric_columns[0].metric(
                    "Total Return", f"{metrics['Total Return']:.2%}"
                )
                metric_columns[1].metric(
                    "Buy & Hold", f"{metrics['Buy & Hold Return']:.2%}"
                )
                metric_columns[2].metric(
                    "Sharpe", f"{metrics['Sharpe Ratio']:.2f}"
                )
                metric_columns[3].metric(
                    "Max Drawdown",
                    f"{metrics['Maximum Drawdown']:.2%}",
                )
                metric_columns[4].metric(
                    "Hit Rate", f"{metrics['Hit Rate']:.2%}"
                )

                equity_figure = go.Figure()
                equity_figure.add_trace(
                    go.Scatter(
                        x=results["timestamp"],
                        y=results["equity"],
                        name="Strategy",
                    )
                )
                equity_figure.add_trace(
                    go.Scatter(
                        x=results["timestamp"],
                        y=results["buy_hold_equity"],
                        name="Buy & Hold",
                    )
                )
                equity_figure.update_layout(
                    title="Equity Curve",
                    xaxis_title="Date",
                    yaxis_title="Portfolio Value ($)",
                )
                st.plotly_chart(equity_figure, width="stretch")

                price_figure = go.Figure()
                price_figure.add_trace(
                    go.Scatter(
                        x=results["timestamp"],
                        y=results["close"],
                        name="Close",
                    )
                )
                price_figure.add_trace(
                    go.Scatter(
                        x=results["timestamp"],
                        y=results["ema_fast"],
                        name=f"EMA {int(fast_ema)}",
                    )
                )
                price_figure.add_trace(
                    go.Scatter(
                        x=results["timestamp"],
                        y=results["ema_slow"],
                        name=f"EMA {int(slow_ema)}",
                    )
                )
                price_figure.update_layout(
                    title=f"{symbol} Price and Moving Averages",
                    xaxis_title="Date",
                    yaxis_title="Price ($)",
                )
                st.plotly_chart(price_figure, width="stretch")

                metrics_frame = pd.DataFrame(
                    {
                        "Metric": list(metrics.keys()),
                        "Value": list(metrics.values()),
                    }
                )
                st.dataframe(metrics_frame, hide_index=True)
        except Exception as exc:
            logger.exception("Backtest failed")
            st.error(f"Backtest failed: {exc}")

else:
    st.warning(
        "Paper mode can submit simulated orders. It never connects to a "
        "real-money Alpaca account."
    )

    st.sidebar.subheader("Risk limits")
    max_position_value = st.sidebar.number_input(
        "Maximum value per position ($)",
        100.0,
        100_000.0,
        settings.max_position_value,
        100.0,
    )
    max_total_exposure = st.sidebar.number_input(
        "Maximum total exposure ($)",
        100.0,
        1_000_000.0,
        settings.max_total_exposure,
        500.0,
    )
    max_open_positions = st.sidebar.number_input(
        "Maximum open positions",
        1,
        50,
        settings.max_open_positions,
    )
    max_daily_loss = st.sidebar.number_input(
        "Maximum daily loss ($)",
        1.0,
        100_000.0,
        settings.max_daily_loss,
        50.0,
    )
    stop_loss_pct = st.sidebar.number_input(
        "Stop loss (%)",
        0.1,
        50.0,
        settings.stop_loss_pct * 100,
        0.5,
    ) / 100
    take_profit_pct = st.sidebar.number_input(
        "Take profit (%)",
        0.1,
        100.0,
        settings.take_profit_pct * 100,
        0.5,
    ) / 100
    refresh_seconds = st.sidebar.number_input(
        "Cycle interval (seconds)",
        min_value=15,
        max_value=3600,
        value=60,
        step=15,
    )

    if "strategy_running" not in st.session_state:
        st.session_state.strategy_running = False
    if "last_cycle" not in st.session_state:
        st.session_state.last_cycle = []

    control1, control2, control3 = st.columns(3)
    if control1.button("Start strategy", type="primary"):
        st.session_state.strategy_running = True
    if control2.button("Stop strategy"):
        st.session_state.strategy_running = False

    emergency_confirm = control3.checkbox("Confirm emergency close")
    if control3.button("Emergency close all"):
        if not emergency_confirm:
            st.error("Check the confirmation box first.")
        else:
            try:
                broker = PaperBroker(settings)
                broker.close_all_positions(cancel_orders=True)
                st.session_state.strategy_running = False
                st.success("All paper positions were requested to close.")
            except Exception as exc:
                st.error(f"Emergency close failed: {exc}")

    if st.session_state.strategy_running:
        st_autorefresh(
            interval=int(refresh_seconds * 1000),
            key="paper_cycle_refresh",
        )

    try:
        broker = PaperBroker(settings)
        account = broker.get_account()
        clock = broker.get_clock()
        positions = broker.get_positions()

        status1, status2, status3, status4 = st.columns(4)
        status1.metric("Mode", "PAPER")
        status2.metric("Connection", "Connected")
        status3.metric(
            "Strategy",
            "Running" if st.session_state.strategy_running else "Stopped",
        )
        status4.metric("Market", "Open" if clock.is_open else "Closed")

        metrics = account_metrics(account)
        metric_columns = st.columns(4)
        metric_columns[0].metric("Equity", f"${metrics['Equity']:,.2f}")
        metric_columns[1].metric("Cash", f"${metrics['Cash']:,.2f}")
        metric_columns[2].metric(
            "Buying Power", f"${metrics['Buying Power']:,.2f}"
        )
        metric_columns[3].metric(
            "Daily P&L", f"${metrics['Daily P&L']:,.2f}"
        )

        if st.session_state.strategy_running:
            engine = TradingEngine(
                settings,
                fast_ema=int(fast_ema),
                slow_ema=int(slow_ema),
                rsi_period=int(rsi_period),
                rsi_min=float(rsi_min),
                rsi_max=float(rsi_max),
                volume_period=int(volume_period),
                max_position_value=float(max_position_value),
                max_total_exposure=float(max_total_exposure),
                max_open_positions=int(max_open_positions),
                max_daily_loss=float(max_daily_loss),
                stop_loss_pct=float(stop_loss_pct),
                take_profit_pct=float(take_profit_pct),
            )
            st.session_state.last_cycle = engine.run_cycle(symbols)

        if st.session_state.last_cycle:
            st.subheader("Latest strategy cycle")
            st.dataframe(
                pd.DataFrame(st.session_state.last_cycle),
                hide_index=True,
                width="stretch",
            )

        st.subheader("Current positions")
        position_table = positions_frame(positions)
        if position_table.empty:
            st.info("No open paper positions.")
        else:
            st.dataframe(
                position_table,
                hide_index=True,
                width="stretch",
                column_config={
                    "Unrealized P&L %": st.column_config.NumberColumn(
                        format="percent"
                    )
                },
            )

        tab1, tab2, tab3 = st.tabs(
            ["Recent signals", "Recent orders", "Recent market data"]
        )
        with tab1:
            st.dataframe(
                store.recent_signals(),
                hide_index=True,
                width="stretch",
            )
        with tab2:
            st.dataframe(
                store.recent_orders(),
                hide_index=True,
                width="stretch",
            )
        with tab3:
            st.dataframe(
                store.recent_market_data(),
                hide_index=True,
                width="stretch",
            )

        st.caption(
            f"Last dashboard update: {datetime.now().astimezone():%Y-%m-%d %H:%M:%S %Z}"
        )
    except Exception as exc:
        logger.exception("Paper dashboard failed")
        st.error(f"Paper dashboard error: {exc}")
