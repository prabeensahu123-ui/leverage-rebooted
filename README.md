# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-11 04:00 IST)

**BTCUSD ~ $47,400** (pullback from the Dec 9–10 relief bounce that reached ~$50.2–53k; lows of the Dec 5 flush were ~$40.8–42k)

Multi-TF chart read (updated after full chart pass):

- **1d**: RSI ~31–34.5 (recovering from extreme oversold into low-30s), bounce score still elevated but tempered by the current pullback, long caution (far below SMA50 mid-60k), ADX still elevated (~52–53, strong trend), lower highs/lower lows structure persists, EMA bearish. Price still ~8–20% below SMA20. From ATH (~$126k Oct 2025) ≈ -62%.
- **4h**: RSI ~45, mixed/neutral-to-bearish, ADX moderate, EMA bearish lean, structure carries lower-lows character with the rebound fading.
- **1h**: RSI ~37, short-term recovery stalling, ADX moderate, mixed-to-lower action on the pullback.
- **15m**: RSI ~43–46, consolidating lower near the pullback lows, moderate ADX, near EMAs.

Funding mild positive (~0.008–0.009% 8h on Binance), Extreme Fear / Fear (index recently ~5–26), sharp drop followed by relief bounce that is now pulling back.

**Implication for signals:**
- Confluence matrix: NO TRADE / MILD_SHORT_BIAS (higher TF bearish structure + residual high ADX dominate; funding not extreme positive for strong short edge).
- Bounce potential still present on Daily after the flush + extreme fear, but the rebound is fading — watch for mean-reversion long only if lower TF confirms a higher-low hold / bullish divergence / volume spike on renewed rebound.
- Avoid aggressive shorts without clear rejection + rising OI against price. High ADX on higher TF favors trend continuation risk until structure breaks (higher low formed and held).
- Consensus from multi-TF: DOWNTREND_CAUTION / MILD_SHORT_BIAS with reduced bounce watch. Short-term recovery stalling; higher TF still control. Flush-rebound flag still active but fading.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, flush-rebound, rebound-fading, caution flags) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 11): confirmed pullback to ~$47.4k after the relief bounce to ~$50–53k from $40.8k lows. Daily still oversold-recovering amid strong bearish multi-TF structure and residual high ADX; rebound fading.
- Enhanced `chart_read.py` v4.3: refined flush-rebound + added simple rebound-fading detection (price rolling over from recent recovery high) to temper bounce-score / short-term recovery credit during failed relief moves, reducing false continuation longs in high-ADX downtrends.
- Updated live market snapshot reflecting ~$47.4k levels, mild funding, Extreme Fear, and ongoing pullback from the bounce.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.
- Next R&D: monitor for higher-low hold on 4h/1d to reduce caution bias; integrate live OI/cluster data more robustly into confluence; consider volume-profile or divergence confirmation on rebound attempts.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
