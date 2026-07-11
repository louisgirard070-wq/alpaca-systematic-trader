# Alpaca Systematic Trader

An end-to-end educational systematic trading system built with Alpaca's
official Python SDK. The project supports:

- Historical backtesting
- Live Alpaca stock market data
- Automated signal generation
- Alpaca paper-order submission
- Position sizing and portfolio risk limits
- Stop-loss and take-profit exits
- Current account, position, signal, and order monitoring
- A Streamlit user interface
- CSV event logs and Python logs
- Unit tests

## Safety

This repository is intentionally restricted to Alpaca paper trading.

- `ALPACA_PAPER=true` is required.
- The broker uses `TradingClient(..., paper=True)`.
- The code raises an error if paper mode is disabled.
- Never place real API credentials in GitHub.

Paper trading is simulated. Results can differ materially from real trading
because of liquidity, slippage, partial fills, outages, and other factors.

## Strategy

The default strategy is a long-only momentum strategy.

### Entry

The system buys when all conditions are true:

1. Fast EMA is above slow EMA.
2. RSI is between the configured minimum and maximum.
3. Current volume is at least its moving average.
4. No position or open order already exists.
5. All portfolio risk checks approve the order.

### Exit

The system closes a position when any condition is true:

- Fast EMA falls below slow EMA.
- The stop-loss level is reached.
- The take-profit level is reached.

### Risk controls

- Maximum value per position
- Maximum total portfolio exposure
- Maximum open positions
- Maximum daily loss
- Maximum order quantity
- Buying-power check
- Duplicate-order prevention
- One position per symbol
- Emergency close-all control

## Architecture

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
execution/broker.py -> Alpaca Paper Trading
        |
        v
monitoring/ + Streamlit UI
```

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

### 4. Create `.env`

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
2. Select a symbol and date range.
3. Adjust strategy parameters.
4. Click **Run backtest**.
5. Review performance metrics, the equity curve, and moving averages.

The backtest shifts positions by one bar to reduce look-ahead bias and allows
a basic transaction-cost assumption.

### Paper Trading mode

1. Choose **Paper Trading**.
2. Confirm the ticker universe.
3. Adjust strategy and risk limits.
4. Click **Start strategy**.
5. The dashboard refreshes automatically and runs one cycle at the selected
   interval while the US stock market is open.
6. Click **Stop strategy** to stop new cycles.

The emergency control requires a confirmation checkbox before requesting that
all paper positions be closed.

## Logs and output

- Python logs: `logs/trading_system.log`
- Signals: `results/signals.csv`
- Orders: `results/orders.csv`
- Market updates: `results/market_data.csv`

These generated files are ignored by Git.

## Limitations

- The strategy is educational and not expected to guarantee profits.
- Paper fills are not equivalent to live fills.
- The backtest is bar-based and does not model a full order book.
- Transaction costs are simplified.
- Free market-data subscriptions can have feed limitations.
- The Streamlit app should remain open for automatic paper cycles.
- A production system would need stronger persistence, alerting, deployment,
  retry logic, and independent process supervision.
