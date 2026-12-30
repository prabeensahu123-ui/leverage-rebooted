# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Streamlit dashboard for multi-timeframe confluence signals on Delta Exchange perps (BTCUSD, ETHUSD, SOLUSD, XAUTUSD, PAXGUSD).

## Features
- Multi-TF (15m / 1h / 4h) technical scoring: RSI, EMA9/21 cross, MACD, PVT, volume confirmation, OI+price bias
- Pair alignment (BTC-ETH, XAUT-PAXG)
- EMA multi-TF alignment (display only)
- ADX regime filter (display + mild score adjustment)
- Volume-enhanced 1h chart
- **News columns (display only):**
  - News_CV — cryptocurrency.cv (free, no key)
  - News_CB — Crypto Briefing (free key required)
  - News_Macro — FXMacroData high-impact USD events (free, no key)
- Paper trading state & Telegram alerts for strong signals

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Secrets (Streamlit Cloud or `.streamlit/secrets.toml`)

### Optional Telegram alerts
- `TELEGRAM_TOKEN`
- `TELEGRAM_CHAT_ID`

### Optional advanced OI/liquidations
- `COINGLASS_API_KEY`

### News_CB (Crypto Briefing — free key)
1. Go to https://newsapi.cryptobriefing.com/start
2. Sign in with email code or Google (no credit card).
3. Copy the API key that appears (shown only once).
4. Add to Streamlit secrets:
   ```
   CB_NEWS_API_KEY = "paste-your-key-here"
   ```
5. Reboot the app. News_CB will then show live sentiment.

Until the key is added, the News_CB column shows “no key”.

**Not financial advice.** Educational signal engine only. Always manage risk; funding, OI and news describe context, not standalone direction.
