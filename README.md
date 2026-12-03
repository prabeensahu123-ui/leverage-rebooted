# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-04 04:00 IST)

**BTCUSD ~ $54,030** (Delta Exchange)

Multi-TF chart read (live):

- **1d**: RSI ~19 (deeply oversold), bounce score 65, long caution (far below SMA50), ADX ~51 (strong trend), lower lows, EMA bearish. Price ~11% below SMA20.
- **4h**: RSI ~38, bounce ~50, ADX ~82 (very strong downtrend), EMA bearish, lower lows.
- **1h**: RSI ~45, bounce 11, ADX ~27, EMA bearish, recent LL. Near SMA20.
- **15m**: More neutral/bullish short-term (RSI ~57, EMA bullish).

Funding mild positive (~0.007%), long accounts dominant (~75-80%+), Extreme Fear. From ATH (~$126k Oct 2025) ≈ -57%. Sharp 24h drop ~9%.

**Implication for signals:**
- Confluence matrix: NO TRADE (short score edges long but funding not extreme, no PA confirm). Higher TF structure remains bearish.
- Bounce potential elevated on Daily (oversold + extreme fear) — watch for mean-reversion long if lower TF confirms (support hold / bullish divergence / volume).
- Avoid aggressive shorts without clear rejection + rising OI against price. High ADX on 4h/1d favors trend continuation risk.
- Consensus from multi-TF: MILD_SHORT_BIAS with bounce watch on daily.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, structure, caution flags) + **new multi_tf_snapshot()** for consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle)

- Added multi-timeframe snapshot & weighted consensus to `chart_read.py` for better higher-TF context.
- Updated market snapshot reflecting ~$54k oversold daily + strong bearish structure.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
