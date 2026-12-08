# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-09 04:00 IST)

**BTCUSD ~ $47,500** (live, continued relief bounce from ~$40.8k lows on Dec 4/5)

Multi-TF chart read (updated after full chart pass):

- **1d**: RSI ~25.5 (oversold, improved from ~11 on Dec 5), bounce score elevated (~65+), long caution (far below SMA50 ~65-70k), ADX ~54 (strong trend), lower highs/lower lows structure, EMA bearish. Price ~15-20% below SMA20 (~56k). From ATH (~$126k Oct 2025) ≈ -62%.
- **4h**: RSI ~47-48, bounce moderate, ADX high (~36-50), EMA bearish, lower lows structure persists.
- **1h**: RSI ~50-55, short-term bounce/recovery consolidating, ADX lower (~13-30), structure mixed-to-higher lows forming on the rebound.
- **15m**: RSI ~60, consolidating near session highs of the bounce, moderate ADX, near EMAs.

Funding mild positive to near-neutral (~0.0008% 8h on Binance), Extreme Fear (index ~7), sharp drop followed by relief bounce of ~15%+ from lows.

**Implication for signals:**
- Confluence matrix: NO TRADE / MILD_SHORT_BIAS (higher TF bearish structure + high ADX dominate; funding not extreme positive for strong short edge).
- Bounce potential elevated on Daily (oversold + extreme fear + active rebound holding) — watch for mean-reversion long if lower TF confirms (higher low hold / bullish divergence / volume spike on rebound).
- Avoid aggressive shorts without clear rejection + rising OI against price. High ADX on 4h/1d favors trend continuation risk until structure breaks (higher low formed and held).
- Consensus from multi-TF: DOWNTREND_CAUTION / MILD_SHORT_BIAS with elevated bounce watch. Short-term recovery in progress but higher TF still control.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, caution flags) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 9): confirmed daily RSI ~25.5 oversold amid strong bearish multi-TF structure and high ADX. Price stabilized ~$47.5k after rebound from $40.8k lows.
- Enhanced `chart_read.py` v4.1 (prior): refined multi-TF consensus with stronger bounce credit on short-term recovery confirmation while higher TF remains oversold/high-ADX (reduces false continuation signals during relief bounces).
- Updated live market snapshot reflecting ~$47.5k levels, Extreme Fear ~7, and ongoing bounce.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.
- Next R&D: monitor for higher-low hold on 4h/1d to reduce caution bias; integrate live OI/cluster data more robustly into confluence.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
