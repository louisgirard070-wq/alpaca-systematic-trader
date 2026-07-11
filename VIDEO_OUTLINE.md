# 10–15 Minute Video Outline

## 0:00–1:00 — Introduction
- Project objective
- Alpaca paper trading only
- Main features

## 1:00–3:00 — Architecture
- Explain data, strategy, risk, execution, monitoring, and UI modules
- Show the folder structure

## 3:00–5:00 — Strategy and risk
- EMA trend rule
- RSI and volume confirmation
- Position sizing
- Exposure, position-count, daily-loss, stop-loss, and take-profit controls

## 5:00–9:00 — Paper-trading demonstration
- Open the Streamlit dashboard
- Show connected paper account
- Start the strategy
- Show market data, a signal, and recent orders
- Show the corresponding paper account in Alpaca

## 9:00–11:00 — Backtest
- Run one ticker
- Explain the equity curve
- Compare strategy and buy-and-hold
- Discuss drawdown, Sharpe ratio, trades, and hit rate

## 11:00–13:00 — Code quality and security
- `.env` and `.gitignore`
- Logging
- Tests
- Error handling
- Paper-only safeguards

## 13:00–15:00 — Limitations and learning
- Paper fills vs. real fills
- Slippage and transaction costs
- Indicator lag and overfitting
- Possible improvements
