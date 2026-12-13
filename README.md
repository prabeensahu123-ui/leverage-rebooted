# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-14 04:00 IST)

**BTCUSD ~ $47,820** (consolidating after Dec 12 pullback from the Dec 9–10 relief bounce to ~$50.5k; Dec 5 flush lows ~$40.8–42k; recent range ~$46.4k–$48.7k; 24h roughly flat to mildly positive)

Multi-TF chart read (full chart pass using live OKX candles):

- **1d**: Price $47,820 | RSI 35.1 (oversold recovering) | ADX 56.4 (strong) | Structure LOWER_HIGHS_LOWER_LOWS | Bounce 39.0 | Flush-rebound=True, rebound-fading=True | SMA20 ~$52.8k (-9.3%), SMA50 ~$64.0k | EMA bearish | long_caution=True | MACD hist +288 (recovering).
- **4h**: Price $47,816 | RSI 62.4 (neutral-bullish, recovered) | ADX 43.5 | Structure still LOWER_HIGHS_LOWER_LOWS | Bounce 10.0 | SMA20/50 near price (slightly above) | EMA bearish | long_caution=False | MACD hist +84.
- **1h**: Price $47,816 | RSI 37.2 | ADX 34.6 | Structure HIGHER_HIGHS_HIGHER_LOWS | Bounce 5.0 | near SMAs | EMA not bearish | MACD hist -29.
- **15m**: Price $47,816 | RSI 37.9 | ADX 23.7 | Structure HIGHER_HIGHS_HIGHER_LOWS | Bounce 5.0 | consolidating | EMA bearish.

Funding mild, Fear & Greed extreme fear range, OI context supportive of prior short liquidations on bounce.

**Implication for signals:**
- Confluence / multi-TF consensus: DOWNTREND_CAUTION / MILD_SHORT_BIAS (score ~-2.16). Flush-rebound active but fading; higher TF (1d/4h) still control with high ADX + lower structure. Lower TFs (1h/15m) showing higher structure — potential early higher-low attempt but not yet confirmed on 4h.
- Bounce potential moderated on Daily (RSI recovering but fading flag + high ADX). Avoid aggressive shorts without rejection + OI rise against price; higher TF trend continuation risk remains until 4h structure shifts to higher lows.
- Consensus remains cautious with bounce watch. Next confirmation would be 4h higher-low hold + RSI sustained above 50 on lower TFs aligning with daily recovery.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, flush-rebound, rebound-fading, caution flags, structure_conflict) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 14): BTC consolidating ~$47.8k after the Dec 5 flush to ~$40.8k, Dec 9-10 relief to ~$50.5k, and Dec 12 pullback. Daily RSI 35.1 recovering, high ADX 56, LL structure, flush+fading flags. 4h RSI 62 but still LL structure. 1h/15m now HH/HL structure. Consensus DOWNTREND_CAUTION / MILD_SHORT_BIAS.
- Enhanced `chart_read.py` v4.6: expanded structure-conflict detection to include 1h higher/mixed structure vs daily lower (captures current 1h HH/HL vs daily LL), refined short-term recovery threshold slightly for daily RSI near 35, added note on 4h RSI recovery while structure lags.
- Updated live market snapshot reflecting ~$47.8k levels and current multi-TF readings.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.
- Next R&D: monitor for 4h structure shift to higher lows to reduce caution bias; integrate live OI/cluster data more robustly into confluence; consider volume-profile or MACD divergence confirmation on rebound attempts; test recovering RSI + lower TF structure signals in high-ADX environments.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
