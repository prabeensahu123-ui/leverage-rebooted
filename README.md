# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-12 04:00 IST)

**BTCUSD ~ $46,750** (continuing pullback from the Dec 9–10 relief bounce that reached ~$50.2–53k; lows of the Dec 5 flush were ~$40.8–42k; 24h range ~$45.6k–$47.4k)

Multi-TF chart read (updated after full chart pass using OKX candles):

- **1d**: RSI ~32.9 (oversold recovering), bounce score ~39 (tempered by fading), long caution (price well below SMA50 ~$65k), ADX elevated (~58.7, strong trend), LOWER_HIGHS_LOWER_LOWS structure, EMA bearish. Price ~-13.4% below SMA20 (~$54k). From ATH (~$126k Oct 2025) ≈ -63%. Flush-rebound active but rebound-fading=True.
- **4h**: RSI ~22.2 (extreme oversold), ADX ~69 high, structure HIGHER_HIGHS_HIGHER_LOWS (potential short-term recovery structure / conflict with daily), EMA bearish, bounce score ~20, long_caution=False on this TF.
- **1h**: RSI ~53.5 (neutral), structure LOWER_HIGHS_LOWER_LOWS, ADX ~26 moderate, bounce ~10, near EMAs.
- **15m**: RSI ~46.4, structure LOWER_HIGHS_HIGHER_LOWS (mixed), ADX ~19 low, consolidating, bounce ~10.

Funding mild positive (~0.0015% 8h on Binance / ~0.002% OI-weighted), Extreme Fear (index ~5–26 across sources, mostly extreme fear), OI ~$5B Binance / ~$35B total (down with price, long unwinding), sharp drop followed by relief bounce that is fading.

**Implication for signals:**
- Confluence matrix: NO TRADE / MILD_SHORT_BIAS (higher TF bearish structure + residual high ADX dominate; funding not extreme positive for strong short edge; extreme fear supports bounce watch but fading tempers it).
- Bounce potential still present on Daily/4H after the flush + extreme fear + extreme 4H RSI, but the rebound is fading and daily structure remains LH/LL — watch for mean-reversion long only if lower TF confirms a higher-low hold / bullish divergence / volume spike on renewed rebound. Structure conflict (4H HH/HL vs Daily LL) noted in v4.4.
- Avoid aggressive shorts without clear rejection + rising OI against price. High ADX on higher TF favors trend continuation risk until structure breaks (higher low formed and held).
- Consensus from multi-TF: DOWNTREND_CAUTION / MILD_SHORT_BIAS with reduced bounce watch. Short-term recovery stalling; higher TF still control. Flush-rebound flag still active but fading.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, flush-rebound, rebound-fading, caution flags, structure_conflict) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 12): confirmed ongoing pullback to ~$46.75k after the relief bounce to ~$50–53k from $40.8k lows. Daily still oversold-recovering amid strong bearish multi-TF structure and high ADX; 4H extreme oversold with HH/HL structure conflict; rebound fading.
- Enhanced `chart_read.py` v4.4: added structure-conflict detection (lower TF higher structure while higher TF lower), slight boost to extreme RSI <25 on 4H for bounce watch, refined multi-TF consensus weighting to better handle relief-bounce failures continuing lower.
- Updated live market snapshot reflecting ~$46.75k levels, mild funding, Extreme Fear (~5–26), OI context, and ongoing pullback from the bounce.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.
- Next R&D: monitor for higher-low hold on 4h/1d to reduce caution bias (watch structure_conflict); integrate live OI/cluster data more robustly into confluence; consider volume-profile or divergence confirmation on rebound attempts; test extreme 4H RSI signals in high-ADX downtrends.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
