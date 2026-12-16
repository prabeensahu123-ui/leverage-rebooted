# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-17 04:00 IST)

**BTCUSD ~ $43,950–$44,100** (continued decline after Dec 16 ~$45.2k reading; tagged ~$42.5k lows then partial recovery; Dec 5 flush lows ~$40.8–42k still the recent extreme; range compressing lower near $44k handle).

Multi-TF chart read (full chart pass using live/recent candles as of late Dec 16 / early Dec 17):

- **1d**: Price ~$44,000 | RSI ~27.5 (deeply oversold, deepened from prior ~29) | ADX ~48.5 (strong) | Structure LOWER_HIGHS_LOWER_LOWS | Bounce elevated (RSI <28 + ~13% below SMA20) | Flush-rebound=True, rebound-fading=True | SMA20 ~$50.6k (~-13%), SMA50 ~$62k | EMA bearish | long_caution=True | MACD hist recovering positive but structure dominates.
- **4h**: Price ~$44,000 | RSI ~37.6 (neutral, recovering) | ADX moderate ~31 | Structure still LOWER_HIGHS_LOWER_LOWS | Bounce moderated | SMA20/50 above price | EMA bearish | long_caution elevated.
- **1h**: Price ~$44,000 | RSI ~48 | ADX lower ~32 | Structure mixed/higher attempt | Bounce low-moderate | near short SMAs | EMA mixed.
- **15m**: Price ~$44,000 | RSI ~65–68 | ADX moderate | Structure mixed | consolidating near lows / short-term bounce attempt.

Funding mild positive (~+0.0068% 8h on Binance — longs paying, not extreme). Fear & Greed remains extreme fear range. OI context shows prior liquidation activity on the flush/bounce; Binance OI ~$5.1B.

**Implication for signals:**
- Confluence / multi-TF consensus: DOWNTREND_CAUTION / MILD_SHORT_BIAS (score more negative than prior due to deeper daily RSI + continued LL structure). Flush-rebound active but fading; higher TF (1d/4h) control with high ADX + lower structure. Lower TFs show only mild recovery attempts.
- Bounce potential elevated on Daily (RSI ~27.5 + distance below SMA20) but tempered by high ADX, LL structure, and mild positive funding. Avoid aggressive shorts without clear rejection + rising OI against price; higher TF trend continuation risk remains until 4h structure shifts to higher lows.
- Consensus remains cautious with stronger bounce watch. Next confirmation would be 4h higher-low hold + RSI sustained above 50 on lower TFs aligning with daily recovery.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, flush-rebound, rebound-fading, caution flags, structure_conflict) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 17): BTC ~$43.95–44.1k after further leg down from Dec 16 levels. Daily RSI ~27.5 (deeper oversold), high ADX ~48.5, LL structure, flush+fading flags. 4h RSI ~37.6 recovering but structure lags. Consensus DOWNTREND_CAUTION / MILD_SHORT_BIAS with elevated bounce watch.
- Enhanced `chart_read.py` v4.8: refined short-term recovery threshold for daily RSI near/below 28–30, added deeper extreme oversold bounce credit on 1d (RSI <28), strengthened high-ADX continuation penalty even with recovering lower-TF RSI.
- Updated live market snapshot reflecting ~$44k levels and current multi-TF readings.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.
- Next R&D: monitor for 4h structure shift to higher lows to reduce caution bias; integrate live OI/cluster data more robustly into confluence; consider volume-profile or MACD divergence confirmation on rebound attempts; test recovering RSI + lower TF structure signals in high-ADX environments with deeper oversold daily readings.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
