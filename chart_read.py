"""
chart_read.py
Live chart snapshot from candles (1h preferred).
Computes structure, bounce potential, and caution flags for the leverage signal engine.
Educational only — not financial advice.

Enhanced: ADX, volume context, improved structure detection, richer bounce score.
v3: EMA9/EMA21 cross + alignment for trend/mean-reversion confluence.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np


def _rsi(closes: List[float], period: int = 14) -> Optional[float]:
    if not closes or len(closes) < period + 1:
        return None
    c = np.asarray(closes, dtype=float)
    d = np.diff(c)
    gains = np.where(d > 0, d, 0.0)
    losses = np.where(d < 0, -d, 0.0)
    avg_gain = float(np.mean(gains[:period]))
    avg_loss = float(np.mean(losses[:period]))
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + float(gains[i])) / period
        avg_loss = (avg_loss * (period - 1) + float(losses[i])) / period
    if avg_loss < 1e-12:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return float(100.0 - (100.0 / (1.0 + rs)))


def _atr(candles: List[Dict], period: int = 14) -> Optional[float]:
    if not candles or len(candles) < period + 2:
        return None
    trs = []
    for i in range(1, len(candles)):
        h = float(candles[i].get("high") or 0)
        l = float(candles[i].get("low") or 0)
        pc = float(candles[i - 1].get("close") or 0)
        if h <= 0 or l <= 0 or pc <= 0:
            continue
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    if len(trs) < period:
        return None
    return float(sum(trs[-period:]) / period)


def _sma(closes: List[float], n: int) -> Optional[float]:
    if not closes or len(closes) < n:
        return None
    return float(np.mean(closes[-n:]))


def _ema(closes: List[float], n: int) -> Optional[float]:
    if not closes or len(closes) < n:
        return None
    c = np.asarray(closes, dtype=float)
    k = 2.0 / (n + 1)
    ema = float(np.mean(c[:n]))
    for x in c[n:]:
        ema = x * k + ema * (1 - k)
    return float(ema)


def _adx(candles: List[Dict], period: int = 14) -> Optional[float]:
    """Simple ADX approximation from true range and directional movement."""
    if not candles or len(candles) < period * 2:
        return None
    highs = np.array([float(c.get("high") or 0) for c in candles])
    lows = np.array([float(c.get("low") or 0) for c in candles])
    closes = np.array([float(c.get("close") or 0) for c in candles])
    if len(highs) < period + 1:
        return None
    up = highs[1:] - highs[:-1]
    down = lows[:-1] - lows[1:]
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    tr = np.maximum(highs[1:] - lows[1:], np.maximum(np.abs(highs[1:] - closes[:-1]), np.abs(lows[1:] - closes[:-1])))
    atr = np.mean(tr[-period:])
    if atr < 1e-8:
        return None
    plus_di = 100 * np.mean(plus_dm[-period:]) / atr
    minus_di = 100 * np.mean(minus_dm[-period:]) / atr
    dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di + 1e-8)
    return float(dx)


def snapshot(candles: List[Dict]) -> Optional[Dict[str, Any]]:
    """Build a compact chart snapshot from OHLCV candles (oldest→newest)."""
    if not candles or len(candles) < 30:
        return None
    closes = [float(c.get("close") or 0) for c in candles]
    volumes = [float(c.get("volume") or 0) for c in candles]
    if any(x <= 0 for x in closes[-5:]):
        return None
    px = closes[-1]
    rsi = _rsi(closes)
    sma20 = _sma(closes, 20)
    sma50 = _sma(closes, 50) if len(closes) >= 50 else None
    ema9 = _ema(closes, 9)
    ema21 = _ema(closes, 21)
    atr = _atr(candles)
    atr_pct = (atr / px * 100.0) if atr and px else None
    adx = _adx(candles)

    vol_sma20 = _sma(volumes, 20) if len(volumes) >= 20 else None
    vol_ratio = (volumes[-1] / vol_sma20) if vol_sma20 and vol_sma20 > 0 else None

    recent_hi = max(float(c.get("high") or 0) for c in candles[-20:])
    recent_lo = min(float(c.get("low") or 0) for c in candles[-20:])
    range_pct = ((recent_hi - recent_lo) / px * 100.0) if px else 0

    higher_highs = False
    lower_lows = False
    if len(closes) >= 15:
        recent = closes[-15:]
        mid = len(recent) // 2
        first_half_max = max(recent[:mid])
        second_half_max = max(recent[mid:])
        first_half_min = min(recent[:mid])
        second_half_min = min(recent[mid:])
        higher_highs = second_half_max > first_half_max
        lower_lows = second_half_min < first_half_min

    # EMA cross detection (simple last-bar)
    ema_cross = None
    ema_bullish = False
    ema_bearish = False
    if ema9 is not None and ema21 is not None and len(closes) >= 22:
        prev_ema9 = _ema(closes[:-1], 9)
        prev_ema21 = _ema(closes[:-1], 21)
        if prev_ema9 is not None and prev_ema21 is not None:
            if prev_ema9 <= prev_ema21 and ema9 > ema21:
                ema_cross = "bullish_cross"
                ema_bullish = True
            elif prev_ema9 >= prev_ema21 and ema9 < ema21:
                ema_cross = "bearish_cross"
                ema_bearish = True
            else:
                ema_bullish = ema9 > ema21
                ema_bearish = ema9 < ema21

    bounce = 0
    if rsi is not None:
        if rsi < 30:
            bounce += 35
        elif rsi < 40:
            bounce += 20
        elif rsi > 70:
            bounce -= 20
    if sma20 and px < sma20:
        dist = (sma20 - px) / sma20 * 100
        bounce += min(30, dist * 4)
    if atr_pct and atr_pct < 1.2:
        bounce += 15
    if range_pct < 3.5:
        bounce += 10
    if vol_ratio and vol_ratio < 0.8:
        bounce += 10
    if adx is not None and adx < 20:
        bounce += 8
    # EMA contribution
    if ema_cross == "bullish_cross" and rsi is not None and rsi < 50:
        bounce += 15
    elif ema_bullish and px < (sma20 or px):
        bounce += 8
    if ema_cross == "bearish_cross":
        bounce -= 10
    bounce = max(0, min(100, int(bounce)))

    long_caution = rsi is not None and rsi < 25 and (sma50 and px < sma50 * 0.95)
    short_caution = rsi is not None and rsi > 75

    notes = []
    if rsi is not None:
        notes.append(f"RSI(14)={rsi:.1f}")
    if sma20:
        notes.append(f"px vs SMA20 {((px - sma20) / sma20 * 100):+.1f}%")
    if ema9 and ema21:
        notes.append(f"EMA9/21 {ema9:.0f}/{ema21:.0f}")
        if ema_cross:
            notes.append(ema_cross.replace("_", " "))
        elif ema_bullish:
            notes.append("EMA bullish align")
        elif ema_bearish:
            notes.append("EMA bearish align")
    if atr_pct:
        notes.append(f"ATR~{atr_pct:.2f}%")
    notes.append(f"20-bar range {range_pct:.1f}%")
    if adx is not None:
        notes.append(f"ADX~{adx:.0f}")
    if vol_ratio is not None:
        notes.append(f"vol/SMA {vol_ratio:.2f}x")
    if higher_highs:
        notes.append("recent HH")
    if lower_lows:
        notes.append("recent LL")

    return {
        "price": px,
        "rsi": round(rsi, 1) if rsi is not None else None,
        "sma20": round(sma20, 1) if sma20 else None,
        "sma50": round(sma50, 1) if sma50 else None,
        "ema9": round(ema9, 1) if ema9 else None,
        "ema21": round(ema21, 1) if ema21 else None,
        "ema_cross": ema_cross,
        "ema_bullish": ema_bullish,
        "ema_bearish": ema_bearish,
        "atr_pct": round(atr_pct, 2) if atr_pct else None,
        "adx": round(adx, 1) if adx is not None else None,
        "vol_ratio": round(vol_ratio, 2) if vol_ratio is not None else None,
        "range_pct": round(range_pct, 1),
        "bounce_score": bounce,
        "bounce_potential": bounce >= 55,
        "long_caution": long_caution,
        "short_caution": short_caution,
        "higher_highs": higher_highs,
        "lower_lows": lower_lows,
        "notes": notes,
    }


def caption(snap: Dict[str, Any]) -> str:
    if not snap:
        return "No snapshot"
    lines = [
        f"Bounce score: {snap.get('bounce_score', 0)}/100",
        f"RSI: {snap.get('rsi')}",
        f"vs SMA20: {((snap.get('price', 0) - (snap.get('sma20') or snap.get('price', 0))) / (snap.get('sma20') or 1) * 100):+.1f}%" if snap.get('sma20') else "",
        f"EMA9/21: {snap.get('ema9')}/{snap.get('ema21')} ({snap.get('ema_cross') or 'aligned'})",
        f"ATR%: {snap.get('atr_pct')} | ADX: {snap.get('adx')}",
        " | ".join(snap.get("notes", [])),
    ]
    if snap.get("long_caution"):
        lines.append("⚠️ LONG caution (deep oversold + far below SMA50)")
    if snap.get("short_caution"):
        lines.append("⚠️ SHORT caution (overbought)")
    if snap.get("bounce_potential"):
        lines.append("Mean-reversion bounce potential elevated")
    return "\n".join(l for l in lines if l)


def multi_tf_snapshot(symbol: str = "BTCUSD", tfs: Optional[List[str]] = None) -> Dict[str, Any]:
    """Fetch and snapshot multiple timeframes. Returns dict of TF -> snapshot + consensus."""
    if tfs is None:
        tfs = ["15m", "1h", "4h", "1d"]
    DELTA = "https://api.india.delta.exchange"
    import requests, time
    results = {}
    for tf in tfs:
        days = {"15m": 3, "1h": 7, "4h": 30, "1d": 90}.get(tf, 7)
        end = int(time.time())
        start = end - days * 86400
        try:
            r = requests.get(
                f"{DELTA}/v2/history/candles",
                params={"resolution": tf, "symbol": symbol, "start": start, "end": end},
                timeout=12,
            ).json()
            rows = r.get("result", []) if isinstance(r, dict) else r
            candles = list(reversed(rows)) if isinstance(rows, list) else []
            snap = snapshot(candles) if candles else None
            results[tf] = snap
        except Exception:
            results[tf] = None
    # Simple consensus: weight higher TF more for bias
    scores = {"long": 0, "short": 0, "bounce": 0}
    weights = {"15m": 1, "1h": 2, "4h": 3, "1d": 4}
    for tf, snap in results.items():
        if not snap:
            continue
        w = weights.get(tf, 1)
        if snap.get("rsi") is not None:
            if snap["rsi"] < 30:
                scores["long"] += w * 2
                scores["bounce"] += w
            elif snap["rsi"] > 70:
                scores["short"] += w * 2
        if snap.get("bounce_potential"):
            scores["bounce"] += w
        if snap.get("ema_bearish"):
            scores["short"] += w
        if snap.get("ema_bullish"):
            scores["long"] += w
        if snap.get("lower_lows"):
            scores["short"] += w // 2
        if snap.get("higher_highs"):
            scores["long"] += w // 2
    total_w = sum(weights.get(tf, 1) for tf in results if results[tf])
    consensus = "NEUTRAL"
    if scores["long"] > scores["short"] * 1.3 and scores["bounce"] > 5:
        consensus = "MEAN_REVERSION_LONG_WATCH"
    elif scores["short"] > scores["long"] * 1.5:
        consensus = "DOWNTREND_CAUTION"
    elif scores["long"] > scores["short"]:
        consensus = "MILD_LONG_BIAS"
    elif scores["short"] > scores["long"]:
        consensus = "MILD_SHORT_BIAS"
    return {
        "symbol": symbol,
        "snapshots": results,
        "scores": scores,
        "consensus": consensus,
        "total_weight": total_w,
    }


def multi_tf_caption(mtf: Dict[str, Any]) -> str:
    if not mtf or not mtf.get("snapshots"):
        return "No multi-TF data"
    lines = [f"Consensus: {mtf.get('consensus')} | scores L/S/B {mtf.get('scores')}"]
    for tf, snap in mtf["snapshots"].items():
        if snap:
            lines.append(f"{tf}: RSI={snap.get('rsi')} bounce={snap.get('bounce_score')} ADX={snap.get('adx')} EMA={'bull' if snap.get('ema_bullish') else 'bear' if snap.get('ema_bearish') else '—'}")
        else:
            lines.append(f"{tf}: n/a")
    return "\n".join(lines)
