# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-05 04:00 IST)

**BTCUSD ~ $47,950** (Delta Exchange live)

Multi-TF chart read (live run of chart_read logic):

- **1d**: RSI ~13.9 (extreme oversold), bounce score ~65, long caution (far below SMA50 ~70k), ADX ~50 (strong trend), lower lows / downtrend structure, EMA bearish. Price ~20% below SMA20.
- **4h**: RSI ~25.1, bounce ~65, ADX ~85 (very strong downtrend), EMA bearish, lower lows.
- **1h**: RSI ~25.2, bounce ~55, ADX ~40, EMA bearish, LL structure.
- **15m**: RSI ~35.5, bounce lower, ADX ~38, EMA bearish.

Funding mild positive (~0.007-0.01% 8h), Extreme Fear (index ~6), sharp recent drop ~10%+. From ATH (~$126k Oct 2025) ≈ -62%.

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

- Full chart review completed: confirmed extreme oversold daily (RSI~14) amid strong bearish multi-TF structure and high ADX.
- Improved `chart_read.py` v4: better pivot-based structure detection, MACD histogram for momentum confluence, refined bounce score (volume spike on oversold, structure weight), stronger higher-TF weighting in consensus.
- Updated live market snapshot reflecting ~$48k levels.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
