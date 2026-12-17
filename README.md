# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-18 04:00 IST)

**BTCUSD ~ $45,700–$46,100** (bounce recovery from Dec 16-17 lows ~$42.5k–$44k after the flush; +4–7% 24h; Dec 5 extremes ~$40.8–42k still the recent deep low; range expanding higher near $46k handle).

Multi-TF chart read (full chart pass using live/recent candles as of late Dec 17 / early Dec 18):

- **1d**: Price ~$45,900 | RSI ~33.5 (recovering from extreme oversold ~27.5) | ADX ~47.5 (strong) | Structure LOWER_HIGHS_LOWER_LOWS | Bounce elevated (RSI recovery + distance below SMA20) | Flush-rebound=True, rebound-fading=False/mild | SMA20 ~$50k (~-8%), SMA50 ~$61k | EMA bearish | long_caution=True | MACD hist positive recovering.
- **4h**: Price ~$45,900 | RSI ~52 (neutral, recovering) | ADX moderate ~25-30 | Structure still LOWER or mixed | Bounce moderated | SMA20/50 above price | EMA mixed/bearish | long_caution elevated.
- **1h**: Price ~$45,900 | RSI ~59 | ADX lower ~35 | Structure mixed/higher attempt | Bounce low-moderate | near short SMAs | EMA mixed/bullish.
- **15m**: Price ~$45,900 | RSI ~55-65 | ADX moderate | Structure mixed | consolidating on the bounce / short-term strength.

Funding mild positive (~+0.0058% 8h OI-weighted — longs paying, not extreme). Fear & Greed remains extreme fear (~8). OI context shows short liquidations on the bounce; Binance OI ~$5.2B.

**Implication for signals:**
- Confluence / multi-TF consensus: DOWNTREND_CAUTION / MILD_SHORT_BIAS transitioning toward NEUTRAL with stronger bounce watch (score less negative due to RSI recovery + lower TF strength). Flush-rebound active and fading reduced; higher TF (1d/4h) still control with high ADX + LL structure. Lower TFs show clearer recovery attempts.
- Bounce potential elevated on Daily (RSI recovery from <28 + distance below SMA20) tempered by high ADX and LL structure. Avoid aggressive shorts without clear rejection; higher TF trend continuation risk remains until 4h structure shifts to higher lows.
- Consensus cautious with elevated bounce watch. Next confirmation would be 4h higher-low hold + RSI sustained above 50 on lower TFs aligning with daily recovery above 35.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, flush-rebound, rebound-fading, caution flags, structure_conflict) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 18): BTC ~$45.7–46.1k bounce from Dec 16-17 ~$43-44k lows. Daily RSI ~33.5 recovering from ~27.5 extreme, high ADX ~47.5, LL structure intact, flush active with fading reduced. 4h RSI ~52, 1h ~59 stronger recovery. Consensus shifting from strong caution toward bounce-watch elevated.
- Enhanced `chart_read.py` v4.9: refined short-term recovery threshold for daily RSI <35 with lower TFs >50, increased recovery credit on 1d RSI lift from sub-30, tempered high-ADX penalty slightly during sustained bounce, slightly higher bounce score for RSI 28-35 recovering zone.
- Updated live market snapshot reflecting ~$46k levels and current multi-TF readings.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.
- Next R&D: monitor for 4h structure shift to higher lows to reduce caution bias; integrate live OI/cluster data more robustly into confluence; consider volume-profile or MACD divergence confirmation on rebound attempts; test recovering RSI + lower TF structure signals in high-ADX environments with deeper oversold daily readings.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
