# Alpaca Systematic Trader

An end-to-end educational systematic trading system built with Alpaca's official Python SDK. The project supports historical backtesting, automated signal generation, Alpaca paper-order execution, portfolio risk controls, live monitoring, logging, and a Streamlit dashboard.

## Video Walkthrough

[Watch the 14-minute project demonstration]https://youtu.be/mvI1ErUBHP0

## Project overview

The goal of this project is to build a complete systematic trading system that connects market data, strategy logic, risk management, order execution, monitoring, and a user interface.

The system is designed for educational use and runs only in Alpaca's paper-trading environment. It does not submit real-money orders.

## Main features

- Historical backtesting with Alpaca market data
- Rule-based signal generation
- Alpaca paper-order submission
- Position sizing and portfolio exposure limits
- Stop-loss and take-profit controls
- Duplicate-order prevention
- Current positions and unrealized P&L
- Recent signals and orders
- Streamlit dashboard
- CSV event logs and Python logs
- Unit tests for strategy and risk logic

## Safety

This repository is intentionally restricted to Alpaca paper trading.

- `ALPACA_PAPER=true` is required.
- The broker uses `TradingClient(..., paper=True)`.
- The program raises an error if paper mode is disabled.
- API keys are loaded from a private `.env` file.
- The `.env` file is excluded from GitHub through `.gitignore`.
- Real API credentials should never be committed to the repository.

Paper trading is simulated. Results may differ from real trading because of liquidity, spreads, slippage, partial fills, rejected orders, outages, and other market conditions.

## Strategy

The current strategy is a long-only breakout and trend-recovery strategy designed primarily for daily stock data.

The strategy attempts to participate in sustained upward price movements while avoiding weak or bearish periods.

### Indicators

The strategy uses the following indicators:

- **EMA 20**: a 20-period exponential moving average that reacts relatively quickly to recent prices.
- **EMA 50**: a slower 50-period exponential moving average used to identify the broader trend.
- **RSI 14**: a 14-period Relative Strength Index used to confirm positive momentum.
- **20-day rolling high**: the highest closing price from the previous 20 trading days.

An exponential moving average gives more weight to recent prices than a simple moving average.

RSI measures the strength of recent gains relative to recent losses and ranges from 0 to 100. An RSI above 50 indicates that recent upward momentum has been stronger than recent downward momentum.

### Entry rule 1: breakout

The system generates a buy signal when all of the following conditions are true:

1. The closing price is above the highest close from the previous 20 trading days.
2. EMA 20 is above EMA 50.
3. The closing price is above EMA 50.
4. RSI is above 50.
5. No position or open order already exists.
6. All portfolio risk checks approve the trade.

This rule attempts to enter when the stock breaks above a recent trading range while already in an established uptrend.

### Entry rule 2: pullback recovery

The system can also generate a buy signal when:

1. EMA 20 is above EMA 50.
2. The previous close was at or below EMA 20.
3. The current close moves back above EMA 20.
4. RSI is above 45.
5. No position or open order already exists.
6. All portfolio risk checks approve the trade.

This rule attempts to enter after a temporary pullback within a larger upward trend.

### Exit rules

The system closes an existing position when any of the following conditions occurs:

- The closing price remains below EMA 20 for two consecutive periods.
- EMA 20 falls below EMA 50.
- The stop-loss level is reached.
- The take-profit level is reached.

The two-period EMA rule helps avoid exiting because of a single small price dip.

## Strategy intuition

The strategy is based on the idea that price trends can persist after a breakout or after a temporary pullback.

The breakout rule attempts to identify new upward momentum. The pullback-recovery rule attempts to enter an existing trend at a better price. EMA 20 and EMA 50 are used to confirm that the broader direction is positive, while RSI is used to confirm that upward momentum is present.

The strategy is not expected to outperform buy-and-hold in every period. During strongly bullish markets, buy-and-hold may produce a higher total return because the strategy can remain in cash while waiting for confirmation. The system should therefore be evaluated using several metrics, including return, volatility, Sharpe ratio, maximum drawdown, number of trades, and hit rate.

## Risk controls

The system includes the following risk-management rules:

- Maximum value per position
- Maximum total portfolio exposure
- Maximum number of open positions
- Maximum daily loss
- Maximum order quantity
- Buying-power check
- Duplicate-order prevention
- One position per symbol
- Stop-loss
- Take-profit
- Emergency close-all control

Before an order is submitted, the risk manager verifies that the order remains within the configured limits.

## System architecture

```text
Alpaca Market Data
        |
        v
data/historical_data.py or data/live_stream.py
        |
        v
strategy/indicators.py
        |
        v
strategy/momentum_strategy.py
        |
        v
risk/risk_manager.py
        |
        v
execution/trading_engine.py
        |
        v
execution/broker.py
        |
        v
Alpaca Paper Trading
        |
        v
monitoring/ + Streamlit UI
```

### Module responsibilities

- `data/`: retrieves and structures historical or live market data.
- `strategy/`: calculates indicators and generates buy, exit, or hold signals.
- `risk/`: validates position size, buying power, exposure, and loss limits.
- `execution/`: translates approved signals into Alpaca paper orders.
- `monitoring/`: records market updates, signals, orders, account values, and P&L.
- `ui/`: presents controls, charts, positions, signals, and account information.
- `tests/`: verifies core strategy and risk-management behavior.

## Folder structure

```text
alpaca-systematic-trader/
├── app.py
├── main.py
├── stream_runner.py
├── requirements.txt
├── .env.example
├── .gitignore
├── config/
├── data/
├── strategy/
├── risk/
├── execution/
├── monitoring/
├── tests/
├── logs/
└── results/
```

## Setup on Windows PowerShell

### 1. Open the project folder

```powershell
cd path\to\alpaca-systematic-trader
```

### 2. Create and activate a virtual environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Create the private `.env` file

```powershell
Copy-Item .env.example .env
```

Edit `.env`:

```text
ALPACA_API_KEY=your_actual_paper_key
ALPACA_SECRET_KEY=your_actual_paper_secret
ALPACA_PAPER=true
ALPACA_DATA_FEED=iex
```

Use Alpaca paper credentials, not live credentials.

### 5. Test the connection

```powershell
python main.py
```

A successful connection displays the paper-account status, equity, cash, buying power, and market clock. No order is submitted during this test.

### 6. Run the dashboard

```powershell
streamlit run app.py
```

### 7. Run tests

```powershell
pytest
```

## Optional command-line modes

Run one paper-strategy cycle:

```powershell
python main.py --cycle --symbols AAPL,MSFT,GOOG
```

Run the independent WebSocket market-data logger:

```powershell
python stream_runner.py
```

The WebSocket logger records live bars in `results/market_data.csv`.

## Dashboard usage

### Backtest mode

1. Choose **Backtest**.
2. Select a stock symbol and date range.
3. Adjust the strategy parameters.
4. Click **Run backtest**.
5. Review the performance metrics, equity curve, and moving averages.

The backtest shifts positions by one bar so that a signal is not applied before the information used to generate it is available. It also supports a simplified transaction-cost assumption.

### Paper-trading mode

1. Choose **Paper Trading**.
2. Confirm the ticker universe.
3. Adjust strategy and risk parameters.
4. Click **Start strategy**.
5. Monitor the account, positions, P&L, signals, and orders.
6. Click **Stop strategy** to stop new strategy cycles.

The emergency close-all control requires confirmation before requesting that all paper positions be closed.

## Performance metrics

The backtest reports:

- Initial cash
- Final equity
- Total return
- Buy-and-hold return
- Compound annual growth rate
- Annualized volatility
- Sharpe ratio
- Maximum drawdown
- Number of trades
- Hit rate

These metrics provide a broader evaluation than total return alone.

## Logs and output

- Python logs: `logs/trading_system.log`
- Signals: `results/signals.csv`
- Orders: `results/orders.csv`
- Market updates: `results/market_data.csv`

These generated files are ignored by Git.

## Limitations

- The strategy is educational and does not guarantee profits.
- The current rules were selected after reviewing historical stock behavior and may be overfit.
- Results on one stock may not generalize to other stocks or market conditions.
- Paper fills are not equivalent to live fills.
- The backtest is bar-based and does not model a full order book.
- Transaction costs and slippage are simplified.
- EMA and RSI are lagging indicators.
- Breakout strategies can generate false signals in sideways markets.
- Free market-data subscriptions may have feed limitations.
- A production system would require stronger persistence, deployment, alerting, retry logic, and independent process supervision.

## Potential improvements

Possible future improvements include:

- Walk-forward testing
- Separate training and testing periods
- Benchmark filters using a broad-market ETF
- Trailing-stop exits
- Volatility-based position sizing
- More realistic slippage and fee models
- A database for long-term event storage
- Cloud deployment and process monitoring
- Email or messaging alerts
- Additional strategies and portfolio allocation rules

## Educational purpose

This project demonstrates how a complete systematic trading system connects market data, indicators, trading signals, risk controls, order execution, monitoring, and a user interface.

The focus is not only on strategy performance, but also on building a reliable and explainable end-to-end trading workflow.