# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Streamlit dashboard for multi-timeframe confluence signals on Delta Exchange perps (BTCUSD, ETHUSD, SOLUSD, XAUTUSD, PAXGUSD).

## Features
- Multi-TF (15m / 1h / 4h) technical scoring: RSI, EMA9/21, SMA, MACD, trend bias, ADX + RSI×ADX gate
- 6-point Funding Confluence Matrix (funding, RSI, long-share, OI+price, liquidation clusters, PA confirmation)
- Live 1h chart with EMA9/21, SMA20/50, Bollinger Bands, directional volume bars
- Automatic CoinGlass snapshot (OI change + nearest liquidation bands) when `COINGLASS_API_KEY` is set
- Chart snapshot / bounce score
- Paper trading state & Telegram alerts for strong signals
- Auto trade plan: risk-based sizing, ATR or liq-peak stops, R:R targets

## Research & Development (current build)
Reviewed full chart + scoring logic. Amendments applied:
- Enhanced 1h chart with EMA9/21 and green/red volume
- Auto-prefill of OI change and nearest liq peaks from CoinGlass client
- Research notes expander documenting edge sources and next candidates
- Consolidated runnable `app.py` (previously split across `_app_src_*.txt`)

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Secrets (Streamlit Cloud or `.streamlit/secrets.toml`)
- `TELEGRAM_TOKEN` / `TELEGRAM_CHAT_ID` (optional alerts)
- `COINGLASS_API_KEY` (optional, enables auto OI + liq bands)
- `CB_NEWS_API_KEY` (optional Crypto Briefing news)

**Not financial advice.** Educational signal engine only. Always manage risk.
