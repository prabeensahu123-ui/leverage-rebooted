# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-10 04:00 IST)

**BTCUSD ~ $50,200** (live, continued relief bounce from ~$40.8k lows on Dec 5; was ~$47.5k on Dec 9)

Multi-TF chart read (updated after full chart pass):

- **1d**: RSI recovering from extreme oversold (prior ~11–25 zone) into high-20s/low-30s, bounce score elevated, long caution (far below SMA50 mid-60k), ADX still elevated (strong trend), lower highs/lower lows structure persists, EMA bearish. Price still ~10–15% below SMA20. From ATH (~$126k Oct 2025) ≈ -60%.
- **4h**: RSI ~45–50, bounce in progress, ADX moderate-to-high, EMA bearish, structure still carries lower-lows character but momentum shifting.
- **1h**: RSI ~50–55, short-term recovery consolidating, ADX lower, mixed-to-higher lows forming on the rebound.
- **15m**: RSI ~55–60, consolidating near session highs of the bounce, moderate ADX, near EMAs.

Funding mild positive to near-neutral (~0.003% 8h on Binance), Extreme Fear improving from absolute lows (index recently ~5–26), sharp drop followed by relief bounce of ~23%+ from Dec 5 lows.

**Implication for signals:**
- Confluence matrix: NO TRADE / MILD_SHORT_BIAS (higher TF bearish structure + residual high ADX dominate; funding not extreme positive for strong short edge).
- Bounce potential elevated on Daily after the flush + extreme fear + active rebound holding — watch for mean-reversion long if lower TF confirms (higher low hold / bullish divergence / volume spike on rebound).
- Avoid aggressive shorts without clear rejection + rising OI against price. High ADX on higher TF favors trend continuation risk until structure breaks (higher low formed and held).
- Consensus from multi-TF: DOWNTREND_CAUTION / MILD_SHORT_BIAS with elevated bounce watch. Short-term recovery in progress but higher TF still control. Flush-rebound flag active.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, flush-rebound, caution flags) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 10): confirmed continued rebound to ~$50.2k from $40.8k lows. Daily still oversold-recovering amid strong bearish multi-TF structure and residual high ADX.
- Enhanced `chart_read.py` v4.2: added flush-rebound detection (deep drawdown + sharp recovery) and stronger short-term recovery credit after flushes in high-ADX environments (further reduces false continuation shorts during relief bounces).
- Updated live market snapshot reflecting ~$50.2k levels, mild funding, Extreme Fear improving, and ongoing bounce.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.
- Next R&D: monitor for higher-low hold on 4h/1d to reduce caution bias; integrate live OI/cluster data more robustly into confluence.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
