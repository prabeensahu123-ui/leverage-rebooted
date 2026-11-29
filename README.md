# Leverage Rebooted — Bitcoin / Multi-Asset Signal Engine

Clean rebuild of the leverage signal + paper trading system.

## Current Market Snapshot (as of ~2026-11-30 04:00 IST)

**BTCUSD ~ $59,340**

- Higher timeframes (4h / Daily): clear downtrend, price well below 50/200 EMAs.
- Daily RSI ~25–26 (deeply oversold). 4h RSI ~40–44, ADX low (~18–20) → weak trend / possible consolidation.
- 1h more neutral (~RSI 45).
- Funding mild positive (~0.005–0.0075%) — longs paying but not extreme.
- Extreme Fear (index ~11). Long accounts dominant (~75%+).
- Significant long-liquidation clusters below (~58.2k–57.8k, 1.5–2.5% away). Short clusters closer above.
- From ATH (~$126k Oct 2025) ≈ -52%. Recent action: mild decline / range after earlier drop from 70k+.

**Implication for signals:**
- Confluence matrix likely NO TRADE or weak. Daily oversold + Extreme Fear favors watching for mean-reversion long if lower TF confirms (support hold / bullish divergence), but higher TF structure remains bearish.
- Bounce score elevated on lower TFs if RSI dips further or price holds recent lows.
- Avoid aggressive shorts without clear rejection + rising OI against price.

## Key Modules

- `funding_confluence.py` — 6-point Funding Confluence Matrix
- `chart_read.py` — live chart snapshot (RSI, SMA distance, bounce score, structure, caution flags)
- `algo_bot/` — paper trading runner (learning mode)
- Streamlit app (assembled from `_app_src_*.txt`) — live chart + confluence scorer + paper status

## Paper Bot

Learning mode active (lower probability thresholds) to collect more trades and failure modes.
GitHub Actions runs the paper check every ~30 min.

## Disclaimer

Educational / research tool only. Not financial advice. Leverage trading is high risk.
