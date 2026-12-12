# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-13 04:00 IST)

**BTCUSD ~ $48,000** (rebounding +2-3% from Dec 12 pullback lows ~$46.5-47k after the Dec 9–10 relief bounce that reached ~$50.2–53k; lows of the Dec 5 flush were ~$40.8–42k; 24h range ~$46.9k–$48.3k)

Multi-TF chart read (updated after full chart pass using recent candles):

- **1d**: RSI ~32-33 (oversold recovering), bounce score moderate (tempered), long caution (price well below SMA50 ~$65k), ADX elevated (~50-58, strong trend), LOWER_HIGHS_LOWER_LOWS structure, EMA bearish. Price ~-10-12% below SMA20 (~$53-54k). From ATH (~$126k Oct 2025) ≈ -62%. Flush-rebound active; rebound-fading tempered by current bounce.
- **4h**: RSI ~50-52 (neutral, recovered from extreme oversold), ADX ~16 low, structure mixed / potential shift toward HH/HL, EMA mixed, bounce score rising, long_caution=False on this TF.
- **1h**: RSI ~60-61 (neutral-bullish), structure mixed/higher, ADX ~26 moderate, near/above EMAs, bounce ~higher.
- **15m**: RSI ~58, structure mixed, ADX ~21 low, consolidating/bouncing.

Funding mild positive to mixed (~0.001-0.007% 8h), Fear & Greed ~7-26 (Extreme Fear to Fear), OI mixed ~$13-25B (shorts more liquidated on bounce), sharp drop followed by relief bounce that is attempting recovery.

**Implication for signals:**
- Confluence matrix: NO TRADE / MILD_SHORT_BIAS shifting toward NEUTRAL with bounce watch (higher TF bearish structure + residual high ADX dominate; funding not extreme; extreme fear supports bounce but higher TF control persists).
- Bounce potential still present on Daily after the flush + extreme fear + recovering RSI, lower TF confirming short-term recovery / potential higher-low; structure conflict (4H mixed vs Daily LL) noted in v4.5.
- Avoid aggressive shorts without clear rejection + rising OI against price. High ADX on higher TF favors trend continuation risk until structure breaks (higher low formed and held).
- Consensus from multi-TF: DOWNTREND_CAUTION / MILD_SHORT_BIAS with active bounce watch. Short-term recovery strengthening; higher TF still control. Flush-rebound flag still active.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, flush-rebound, rebound-fading, caution flags, structure_conflict) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 13): confirmed rebound to ~$48k after Dec 12 pullback from the relief bounce to ~$50–53k from $40.8k lows. Daily still oversold-recovering amid strong bearish multi-TF structure and high ADX; 4H now neutral RSI with mixed structure; rebound attempting recovery.
- Enhanced `chart_read.py` v4.5: refined structure-conflict detection for recovering lower TFs, adjusted extreme RSI boost thresholds as 4H RSI normalizes, refined multi-TF consensus weighting to better handle bounce attempts in high-ADX downtrends.
- Updated live market snapshot reflecting ~$48k levels, mild funding, Extreme Fear (~7-26), OI context, and ongoing recovery attempt from the pullback.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.
- Next R&D: monitor for higher-low hold on 4h/1d to reduce caution bias (watch structure_conflict); integrate live OI/cluster data more robustly into confluence; consider volume-profile or divergence confirmation on rebound attempts; test recovering RSI signals in high-ADX environments.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
