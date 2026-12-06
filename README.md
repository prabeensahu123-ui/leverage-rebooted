# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-07 04:00 IST)

**BTCUSD ~ $46,100** (live, rebounded from ~$40.8k lows)

Multi-TF chart read (updated after full chart pass):

- **1d**: RSI ~15-23 (extreme oversold), bounce score elevated (~70+), long caution (far below SMA50 ~66-70k), ADX ~53 (strong trend), lower highs/lower lows structure, EMA bearish. Price ~20%+ below SMA20 (~58k). From ATH (~$126k Oct 2025) ≈ -63%.
- **4h**: RSI ~41, bounce moderate-high, ADX high (~50+), EMA bearish, lower lows structure persists.
- **1h**: RSI ~60, short-term bounce/recovery, ADX ~30, structure mixed-to-higher lows forming on the rebound.
- **15m**: RSI ~50-60, consolidating near session highs of the bounce, low-moderate ADX, near EMAs.

Funding mild positive to near-neutral (~0.0008% 8h avg), Extreme Fear (index ~8), sharp drop followed by relief bounce ~6-7% in 24h.

**Implication for signals:**
- Confluence matrix: NO TRADE / MILD_SHORT_BIAS (higher TF bearish structure + high ADX dominate; funding not extreme positive for strong short edge).
- Bounce potential elevated on Daily (extreme oversold + fear + active rebound) — watch for mean-reversion long if lower TF confirms (higher low hold / bullish divergence / volume spike on rebound).
- Avoid aggressive shorts without clear rejection + rising OI against price. High ADX on 4h/1d favors trend continuation risk until structure breaks (higher low formed and held).
- Consensus from multi-TF: DOWNTREND_CAUTION / MILD_SHORT_BIAS with elevated bounce watch. Short-term recovery in progress but higher TF still control.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, caution flags) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 7): confirmed extreme oversold daily (RSI~15-23) amid strong bearish multi-TF structure and high ADX. Price rebounded to ~$46.1k from $40.8k lows.
- Enhanced `chart_read.py` v4.1: refined multi-TF consensus with stronger bounce credit on short-term recovery confirmation while higher TF remains oversold/high-ADX (reduces false continuation signals during relief bounces).
- Updated live market snapshot reflecting ~$46.1k levels, Extreme Fear ~8, and active bounce.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
