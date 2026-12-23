# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Streamlit dashboard for multi-timeframe confluence signals on Delta Exchange perps (BTCUSD, ETHUSD, SOLUSD, XAUTUSD, PAXGUSD).

## Features
- Multi-TF (15m / 1h / 4h) technical scoring: RSI, EMA9/21 cross, MACD, PVT, volume confirmation, OI+price bias
- Pair alignment (BTC-ETH, XAUT-PAXG)
- Funding rate + regime display (crowding / leverage risk context)
- Enhanced 1h candlestick chart with EMA9/21 + volume bars
- Paper trading state & Telegram alerts for strong signals
- Supporting modules for funding confluence, forecasting, regime, etc.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

Set secrets (Streamlit Cloud or `.streamlit/secrets.toml`):
- `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID` (optional alerts)
- `COINGLASS_API_KEY` (optional for advanced OI/liq)

**Not financial advice.** Educational signal engine only. Always manage risk; funding and OI describe positioning, not standalone direction.
