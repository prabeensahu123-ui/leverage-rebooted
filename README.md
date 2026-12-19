# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-20 04:00 IST)

**BTCUSD ~ $47,100–$47,200** (continued bounce recovery from recent Dec lows ~$40.8k–$44k after the flush; +2.5–3.5% 24h; range expanding higher toward $47k+ handle).

Multi-TF chart read (full chart pass using live/recent candles as of late Dec 19 / early Dec 20):

- **1d**: Price ~$47,100 | RSI ~33–38 (recovering from extreme oversold) | ADX ~47 (strong) | Structure LOWER_HIGHS_LOWER_LOWS | Bounce elevated (RSI recovery + distance below SMA20) | Flush-rebound=True, rebound-fading=False/mild | SMA20 ~$48.5–49k (~-3 to -5%), SMA50 ~$60k | EMA bearish | long_caution=True | MACD hist positive recovering.
- **4h**: Price ~$47,100 | RSI ~58–60 (neutral-to-bullish, recovering) | ADX moderate ~20 | Structure mixed or lower | Bounce moderate | SMA20/50 near or above price on shorter | EMA mixed/bullish.
- **1h**: Price ~$47,100 | RSI ~60–63 | ADX ~30 | Structure mixed/higher attempt | Bounce low-moderate | near short SMAs | EMA mixed/bullish.
- **15m**: Price ~$47,100 | RSI ~50 | ADX moderate | Structure mixed | consolidating on the bounce / short-term strength.

Funding mild positive (~+0.008–0.01% 8h OI-weighted — longs paying, not extreme). Fear & Greed remains extreme fear to fear (~8–30). OI context shows short liquidations on the bounce; Binance/aggregated OI elevated.

**Implication for signals:**
- Confluence / multi-TF consensus: DOWNTREND_CAUTION / MILD_SHORT_BIAS transitioning toward NEUTRAL with stronger bounce watch (score less negative due to RSI recovery + lower TF strength). Flush-rebound active and fading reduced; higher TF (1d/4h) still control with high ADX + LL structure. Lower TFs show clearer recovery attempts at higher levels.
- Bounce potential elevated on Daily (RSI recovery + distance below SMA20) tempered by high ADX and LL structure. Avoid aggressive shorts without clear rejection; higher TF trend continuation risk remains until 4h structure shifts to higher lows.
- Consensus cautious with elevated bounce watch. Next confirmation would be 4h higher-low hold + RSI sustained above 50 on lower TFs aligning with daily recovery above 35–38.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, flush-rebound, rebound-fading, caution flags, structure_conflict) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 20): BTC ~$47.1–47.2k bounce continuation from Dec lows ~$40.8–44k. Daily RSI ~33–38 recovering, high ADX ~47, LL structure intact, flush active with fading reduced. 4h RSI ~58–60, 1h ~60–63 stronger recovery. Consensus shifting from strong caution toward bounce-watch elevated at higher price levels.
- Enhanced `chart_read.py` v5.0: updated docstring and multi_tf notes for continued bounce to ~$47k zone, refined recovery thresholds holding with daily RSI <35 and stronger lower-TF alignment, tempered high-ADX penalty on sustained higher levels.
- Updated live market snapshot reflecting ~$47k levels and current multi-TF readings.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.
- Next R&D: monitor for 4h structure shift to higher lows to reduce caution bias; integrate live OI/cluster data more robustly into confluence; consider volume-profile or MACD divergence confirmation on rebound attempts; test recovering RSI + lower TF structure signals in high-ADX environments with deeper oversold daily readings as price challenges $47–48k.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
