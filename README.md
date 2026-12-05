# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-06 04:00 IST)

**BTCUSD ~ $43,430** (Delta Exchange live)

Multi-TF chart read (live run of chart_read logic):

- **1d**: RSI ~11.6 (extreme oversold), bounce score elevated (~70+), long caution (far below SMA50 ~70k), ADX ~55 (strong trend), lower lows / downtrend structure, EMA bearish. Price ~26% below SMA20.
- **4h**: RSI ~20.7, bounce high, ADX ~72 (very strong downtrend), EMA bearish, lower lows.
- **1h**: RSI ~41.5, bounce moderate, ADX ~22, price near SMA20, structure mixed/range.
- **15m**: RSI ~51, consolidating, low ADX, near EMAs.

Funding mild positive (~0.006-0.02% 8h), Extreme Fear (index ~9), sharp recent drop ~15-20% in 24h. From ATH (~$126k Oct 2025) ≈ -65%.

**Implication for signals:**
- Confluence matrix: NO TRADE / MILD_SHORT_BIAS (higher TF bearish structure dominates; funding not extreme positive for short edge). 
- Bounce potential elevated on Daily/4h (extreme oversold + fear) — watch for mean-reversion long if lower TF confirms (support hold / bullish divergence / volume spike on rebound).
- Avoid aggressive shorts without clear rejection + rising OI against price. High ADX on 4h/1d favors trend continuation risk until structure breaks.
- Consensus from multi-TF: DOWNTREND_CAUTION / MILD_SHORT_BIAS with bounce watch on daily.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, caution flags) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed: confirmed extreme oversold daily (RSI~12) amid strong bearish multi-TF structure and high ADX. Price ~$43.4k.
- Deployed full `chart_read.py` v4: pivot-based structure detection, MACD histogram, refined bounce score (volume spike on oversold, structure weight), stronger higher-TF weighting in consensus.
- Updated live market snapshot reflecting ~$43.4k levels and Extreme Fear ~9.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
