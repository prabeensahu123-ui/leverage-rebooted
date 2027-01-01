"""
chart_read.py
Live chart snapshot from candles (1h preferred).
Computes structure, bounce potential, and caution flags for the leverage signal engine.
Educational only — not financial advice.

Enhanced v5.2 (Jan 2 2027 chart pass): BTC consolidating ~$47.6–47.9k after rebound from Dec lows ~$40.8–43k toward $50–51k rejection (current ~$47.7k, -3% to -3.5% 24h).
Daily RSI ~44–48 neutral (recovering from early-Dec extremes ~11–20); 1h RSI ~25–26 oversold, 4h ~38–48 mixed.
Broader structure remains LOWER_HIGHS_LOWER_LOWS / downtrend (price well below 50d ~$53k and 200d ~$67–68k); short-term flush-rebound from Dec still active but fading/consolidating after $50k area rejection.
Key zone: support $46.4–47.7k, resistance $48.5–51k. High-ADX caution tempered on lower TFs; bounce watch elevated on 1h oversold within range, but avoid aggressive longs without confirmed higher-low on 4h and hold above $47.5k.
Neutral / mild short bias overall until range resolution.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np


def _closes(candles: List[Dict]) -> np.ndarray:
    return np.array([float(c["close"]) for c in candles], dtype=float)


def _highs(candles: List[Dict]) -> np.ndarray:
    return np.array([float(c["high"]) for c in candles], dtype=float)


def _lows(candles: List[Dict]) -> np.ndarray:
    return np.array([float(c["low"]) for c in candles], dtype=float)


def _vols(candles: List[Dict]) -> np.ndarray:
    return np.array([float(c.get("volume") or 0) for c in candles], dtype=float)


def rsi(prices: np.ndarray, period: int = 14) -> float:
    if len(prices) < period + 1:
        return 50.0
    deltas = np.diff(prices)
    gains = np.clip(deltas, 0, None)
    losses = np.clip(-deltas, 0, None)
    avg_gain = np.mean(gains[-period:])
    avg_loss = np.mean(losses[-period:])
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return float(100 - (100 / (1 + rs)))


def sma(prices: np.ndarray, period: int) -> float:
    if len(prices) == 0:
        return 0.0
    return float(np.mean(prices[-period:]))


def ema(prices: np.ndarray, period: int) -> float:
    if len(prices) == 0:
        return 0.0
    k = 2.0 / (period + 1)
    e = float(np.mean(prices[:period])) if len(prices) >= period else float(prices[0])
    for p in prices[period:]:
        e = p * k + e * (1 - k)
    return float(e)


def macd(prices: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> tuple[float, float, float]:
    if len(prices) < slow + signal:
        return 0.0, 0.0, 0.0
    def _ema_series(arr, p):
        out = np.empty(len(arr))
        out[0] = arr[0]
        k = 2.0 / (p + 1)
        for i in range(1, len(arr)):
            out[i] = arr[i] * k + out[i - 1] * (1 - k)
        return out
    ema_f = _ema_series(prices, fast)
    ema_s = _ema_series(prices, slow)
    macd_line = ema_f - ema_s
    sig = _ema_series(macd_line, signal)
    hist = macd_line[-1] - sig[-1]
    return float(macd_line[-1]), float(sig[-1]), float(hist)


def adx(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> float:
    if len(closes) < period * 2:
        return 25.0
    tr = np.maximum(highs[1:] - lows[1:], np.maximum(np.abs(highs[1:] - closes[:-1]), np.abs(lows[1:] - closes[:-1])))
    atr = np.mean(tr[-period:])
    plus_dm = np.maximum(highs[1:] - highs[:-1], 0.0)
    minus_dm = np.maximum(lows[:-1] - lows[1:], 0.0)
    plus_di = 100 * np.mean(plus_dm[-period:]) / (atr + 1e-9)
    minus_di = 100 * np.mean(minus_dm[-period:]) / (atr + 1e-9)
    dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di + 1e-9)
    return float(np.clip(dx, 0, 100))


def _detect_structure(highs: np.ndarray, lows: np.ndarray, lookback: int = 20) -> str:
    """Simple pivot-based: higher highs/lows or lower."""
    if len(highs) < lookback * 2:
        return "RANGE"
    recent_h = highs[-lookback:]
    prev_h = highs[-lookback*2:-lookback]
    recent_l = lows[-lookback:]
    prev_l = lows[-lookback*2:-lookback]
    hh = np.max(recent_h) > np.max(prev_h)
    hl = np.min(recent_l) > np.min(prev_l)
    lh = np.max(recent_h) < np.max(prev_h)
    ll = np.min(recent_l) < np.min(prev_l)
    if hh and hl:
        return "HIGHER_HIGHS_HIGHER_LOWS"
    if lh and ll:
        return "LOWER_HIGHS_LOWER_LOWS"
    if lh and hl:
        return "LOWER_HIGHS_HIGHER_LOWS"  # possible range or compression
    if hh and ll:
        return "HIGHER_HIGHS_LOWER_LOWS"
    return "MIXED"


def _detect_flush_rebound(closes: np.ndarray, lookback: int = 30) -> bool:
    """True if recent deep drawdown (>15%) followed by sharp recovery (>8% from low)."""
    if len(closes) < lookback + 5:
        return False
    window = closes[-lookback:]
    recent_low = float(np.min(window))
    recent_high = float(np.max(window[:-5]))  # high before the most recent bars
    if recent_high <= 0 or recent_low <= 0:
        return False
    drawdown = (recent_high - recent_low) / recent_high
    recovery = (closes[-1] - recent_low) / recent_low
    return drawdown > 0.15 and recovery > 0.08


def _detect_rebound_fading(closes: np.ndarray, lookback: int = 15) -> bool:
    """True if price has rolled over >3% from the recent recovery high after a flush-rebound setup."""
    if len(closes) < lookback:
        return False
    window = closes[-lookback:]
    recent_high = float(np.max(window))
    if recent_high <= 0:
        return False
    fade = (recent_high - closes[-1]) / recent_high
    return fade > 0.03


def bounce_score(rsi_val: float, price: float, sma20: float, vol_spike: bool, structure: str, flush_rebound: bool = False, rebound_fading: bool = False) -> float:
    """0-100 refined bounce potential. v5.2: mild extra credit for lower-TF oversold in range consolidation."""
    score = 0.0
    if rsi_val < 20:
        score += 50
    elif rsi_val < 28:
        score += 40  # slightly higher for current 1h ~25 zone
    elif rsi_val < 35:
        score += 24
    elif rsi_val < 40:
        score += 12
    dist = (price / sma20 - 1) * 100 if sma20 > 0 else 0
    if dist < -15:
        score += 28
    elif dist < -10:
        score += 18
    elif dist < -8:
        score += 12
    if vol_spike and rsi_val < 35:
        score += 15
    if "LOWER" in structure:
        score += 12  # downtrend but oversold bounce watch
    elif "HIGHER" in structure:
        score -= 5
    if flush_rebound:
        score += 12  # extra credit for confirmed flush + rebound
    if rebound_fading:
        score -= 10  # temper on fading after higher rejection
    return float(np.clip(score, 0, 100))


def snapshot(candles: List[Dict]) -> Optional[Dict[str, Any]]:
    if not candles or len(candles) < 30:
        return None
    closes = _closes(candles)
    highs = _highs(candles)
    lows = _lows(candles)
    vols = _vols(candles)
    price = float(closes[-1])
    rsi14 = rsi(closes)
    sma20 = sma(closes, 20)
    sma50 = sma(closes, 50)
    ema20 = ema(closes, 20)
    ema50 = ema(closes, 50)
    macd_line, macd_sig, macd_hist = macd(closes)
    adx_val = adx(highs, lows, closes)
    structure = _detect_structure(highs, lows)
    vol_avg = np.mean(vols[-20:]) if len(vols) >= 20 else np.mean(vols)
    vol_spike = vols[-1] > vol_avg * 1.8 if vol_avg > 0 else False
    flush_rebound = _detect_flush_rebound(closes)
    rebound_fading = _detect_rebound_fading(closes) if flush_rebound else False
    b_score = bounce_score(rsi14, price, sma20, vol_spike, structure, flush_rebound, rebound_fading)
    ema_bearish = ema20 < ema50
    long_caution = price < sma50 * 0.85
    return {
        "price": round(price, 2),
        "rsi": round(rsi14, 1),
        "sma20": round(sma20, 2),
        "sma50": round(sma50, 2),
        "ema20": round(ema20, 2),
        "ema50": round(ema50, 2),
        "macd_hist": round(macd_hist, 2),
        "adx": round(adx_val, 1),
        "structure": structure,
        "bounce_score": round(b_score, 1),
        "vol_spike": vol_spike,
        "flush_rebound": flush_rebound,
        "rebound_fading": rebound_fading,
        "ema_bearish": ema_bearish,
        "long_caution": long_caution,
        "pct_below_sma20": round((price / sma20 - 1) * 100, 1) if sma20 else 0,
        "n_candles": len(candles),
    }


def multi_tf_snapshot(snapshots: Dict[str, Dict]) -> Dict[str, Any]:
    """Stronger higher-TF weighting + flush-rebound short-term recovery credit tempered by fading.
    v5.2: refined for Jan 2027 range consolidation ~$47.7k after $50k rejection. Daily RSI neutral ~45,
    1h oversold ~25. Bounce credit on lower TFs elevated but tempered; overall neutral/mild short until range break.
    High-ADX continuation risk persists on higher TFs; confirm higher-low before aggressive longs."""
    weights = {"1d": 4.0, "4h": 3.0, "1h": 2.0, "15m": 1.0}
    score = 0.0
    total_w = 0.0
    notes = []
    daily = snapshots.get("1d") or {}
    h4 = snapshots.get("4h") or {}
    short_term_recovery = False
    h1 = snapshots.get("1h") or {}
    m15 = snapshots.get("15m") or {}
    flush_active = daily.get("flush_rebound") or h1.get("flush_rebound") or h4.get("flush_rebound")
    fading_active = daily.get("rebound_fading") or h1.get("rebound_fading") or h4.get("rebound_fading")
    # Expanded recovery flag for current oversold lower TFs even if daily not extreme
    if (h1.get("rsi", 50) < 30 or m15.get("rsi", 50) < 30) and daily.get("rsi", 50) < 50:
        short_term_recovery = True
    # structure conflict: lower TF (4h or 1h) higher/mixed structure while daily lower
    structure_conflict = (
        (("HIGHER" in h4.get("structure", "") or "MIXED" in h4.get("structure", "")) or
         ("HIGHER" in h1.get("structure", "") or "MIXED" in h1.get("structure", "")))
        and "LOWER" in daily.get("structure", "")
    )
    for tf, w in weights.items():
        s = snapshots.get(tf)
        if not s:
            continue
        total_w += w
        bias = 0.0
        if "LOWER" in s.get("structure", ""):
            bias -= 1.5
        if s.get("ema_bearish"):
            bias -= 1.0
        if s.get("adx", 0) > 40 and "LOWER" in s.get("structure", ""):
            bias -= 0.5  # slightly tempered penalty during bounce phase
        if s.get("bounce_score", 0) > 60:
            bias += 1.0
        if s.get("rsi", 50) < 25:
            bias += 1.2  # stronger boost for extreme/current oversold
        elif s.get("rsi", 50) < 30 and tf in ("1h", "15m"):
            bias += 0.8
        elif s.get("rsi", 50) < 35 and tf == "1d":
            bias += 0.4
        # stronger credit when short-term recovery coincides with flush-rebound, tempered if fading
        if short_term_recovery and tf in ("1h", "15m"):
            credit = 1.5 if flush_active else 1.1
            if fading_active:
                credit *= 0.6  # tempered on fading after rejection
            bias += credit
        if s.get("flush_rebound") and tf in ("1d", "4h"):
            bias += 0.5
        if s.get("rebound_fading") and tf in ("1d", "4h", "1h"):
            bias -= 0.4  # mild penalty on fading
        if structure_conflict and tf in ("4h", "1h"):
            bias += 0.3  # mild credit for potential higher-low attempt
        score += bias * w
        notes.append(f"{tf}: RSI {s['rsi']} bounce {s['bounce_score']} {s['structure']} flush={s.get('flush_rebound', False)} fading={s.get('rebound_fading', False)}")
    consensus = score / total_w if total_w else 0
    if consensus <= -1.2:
        label = "DOWNTREND_CAUTION / MILD_SHORT_BIAS"
    elif consensus <= -0.4:
        label = "MILD_SHORT_BIAS"
    elif consensus >= 0.8:
        label = "BOUNCE_WATCH / MILD_LONG_BIAS"
    else:
        label = "NEUTRAL / NO TRADE"
    return {
        "consensus_score": round(consensus, 2),
        "label": label,
        "notes": notes,
        "weights_used": weights,
        "short_term_recovery": short_term_recovery,
        "flush_rebound_active": bool(flush_active),
        "rebound_fading_active": bool(fading_active),
        "structure_conflict": structure_conflict,
    }
