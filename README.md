# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-12-21 04:00 IST)

**BTCUSD ~ $46,350–$46,450** (mild pullback/consolidation from prior bounce high ~$47.0–47.4k; Dec 20 close ~$46.39k, -1.5% 24h; range holding above recent Dec lows ~$40.8–44k).

Multi-TF chart read (full chart pass using live/recent candles as of late Dec 20 / early Dec 21):

- **1d**: Price ~$46,400 | RSI ~33–37 (still recovering from extreme oversold but paused) | ADX ~45 (strong) | Structure LOWER_HIGHS_LOWER_LOWS | Bounce elevated but fading watch (RSI recovery + distance below SMA20 ~ -3%) | Flush-rebound=True, rebound-fading=True/mild after $47.4k rejection | SMA20 ~$47.9k (~-3%), SMA50 ~$59.6k | EMA bearish | long_caution=True | MACD hist mixed/recovering.
- **4h**: Price ~$46,400 | RSI ~52–55 (neutral, consolidating) | ADX moderate ~22 | Structure mixed or lower | Bounce moderate with fade risk | SMA20/50 near or above price on shorter | EMA mixed.
- **1h**: Price ~$46,400 | RSI ~55–58 | ADX ~28 | Structure mixed | consolidating on the dip / short-term strength tempered.
- **15m**: Price ~$46,400 | RSI ~48–52 | ADX moderate | Structure mixed | range-bound after rejection.

Funding mild positive (~+0.005–0.006% 8h OI-weighted — longs paying, not extreme). Fear & Greed remains extreme fear (~13). OI context shows some long unwinding on the pullback; aggregated OI elevated but down slightly.

**Implication for signals:**
- Confluence / multi-TF consensus: DOWNTREND_CAUTION / MILD_SHORT_BIAS with elevated bounce watch tempered by fading (score less negative due to RSI recovery but higher fading penalty). Flush-rebound active and fading elevated; higher TF (1d/4h) still control with high ADX + LL structure. Lower TFs show mixed recovery attempts at lower levels.
- Bounce potential elevated on Daily (RSI recovery + distance below SMA20) tempered by high ADX, LL structure, and mild fading after $47.4k high. Avoid aggressive shorts without clear rejection below $46k; higher TF trend continuation risk remains until 4h structure shifts to higher lows.
- Consensus cautious with elevated bounce watch but fading risk. Next confirmation would be 4h higher-low hold above $46k + RSI sustained above 50 on lower TFs aligning with daily recovery above 35.

## Key Modules

- `chart_read.py` — live chart snapshot (RSI, SMA/EMA, ADX, bounce score, swing structure, MACD hist, flush-rebound, rebound-fading, caution flags, structure_conflict) + multi_tf_snapshot() for weighted consensus
- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `algo_bot/` — paper trading runner (learning mode) + ML signal engine
- Streamlit app (from `_app_src_*.txt` or consolidated) — live chart + confluence scorer + paper status + trade planner

## Amendments (R&D cycle — Dec 2026)

- Full chart review completed (Dec 21): BTC ~$46.35–46.45k mild pullback from Dec 19/20 highs ~$47.0–47.4k after bounce from Dec lows ~$40.8–44k. Daily RSI ~33–37 recovering, high ADX ~45, LL structure intact, flush active with fading elevated. 4h RSI ~52–55 neutral, 1h ~55–58 mixed. Consensus remaining caution with bounce-watch tempered by fading.
- Enhanced `chart_read.py` v5.1: updated docstring and multi_tf notes for mild pullback to ~$46.4k zone, refined recovery thresholds holding with daily RSI <35, stronger fading temper (bounce_score -10, multi_tf credit *0.55 / bias -0.4), high-ADX penalty retained.
- Updated live market snapshot reflecting ~$46.4k levels and current multi-TF readings.
- App source remains fragmented for size; recommend consolidating into single `app.py` for maintainability.
- Next R&D: monitor for 4h structure shift to higher lows or break of $46k to adjust caution/fading bias; integrate live OI/cluster data more robustly into confluence; consider volume-profile or MACD divergence confirmation on rebound attempts; test recovering RSI + lower TF structure signals in high-ADX environments with deeper oversold daily readings as price challenges $46–47k.

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
