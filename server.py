"""
Leverage Rebooted — Production FastAPI Backend
Serves live Delta Exchange India feeds, multi-TF confluence signals,
interactive chart indicators (EMA9/21, Bollinger Bands, RSI, ADX, Forecast),
squeeze scanner, structure entry planner, funding confluence scorer,
risk-based position sizer, and paper trading analytics.

Educational signal engine only — not financial advice.
"""
from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from features import adx as compute_adx_fast
from features import classic_pivots, volume_zscore
from forecasting import forecast_from_ohlcv
from funding_confluence import (
    REGIME_BIAS,
    funding_regime,
    position_size,
    run_confluence,
)
from market_context import fetch_dvol, session_label, vol_bucket
from regime import classify_regime
from signal_engine import generate_signal
from squeeze_scanner import squeeze_handoff
from structure_entry import plan_entry, structure_levels
from trade_analysis import adx_di_from_candles

try:
    from algo_bot import config as bot_config
except Exception:
    bot_config = None

DELTA = "https://api.india.delta.exchange"
ASSETS = ["BTCUSD", "ETHUSD", "SOLUSD", "XAUTUSD", "PAXGUSD"]
LABELS = {
    "BTCUSD": "BTC",
    "ETHUSD": "ETH",
    "SOLUSD": "SOL",
    "XAUTUSD": "XAUT",
    "PAXGUSD": "PAXG",
}
ASSET_NAMES = {
    "BTCUSD": "Bitcoin Perp",
    "ETHUSD": "Ethereum Perp",
    "SOLUSD": "Solana Perp",
    "XAUTUSD": "Tether Gold Perp",
    "PAXGUSD": "PAX Gold Perp",
}
PAIR_MAP = {
    "BTCUSD": "ETHUSD",
    "ETHUSD": "BTCUSD",
    "XAUTUSD": "PAXGUSD",
    "PAXGUSD": "XAUTUSD",
}
CONF_TFS = {
    "15m": {"resolution": "15m", "days": 5, "label": "15m"},
    "1h": {"resolution": "1h", "days": 7, "label": "1h"},
    "4h": {"resolution": "4h", "days": 30, "label": "4h"},
}
EMA_MTF_TFS = [
    {"key": "15m", "resolution": "15m", "days": 5},
    {"key": "30m", "resolution": "30m", "days": 7},
    {"key": "1h", "resolution": "1h", "days": 7},
    {"key": "4h", "resolution": "4h", "days": 30},
]
CHART_TFS = {
    "15m": {"resolution": "15m", "days": 4, "step_sec": 900},
    "30m": {"resolution": "30m", "days": 7, "step_sec": 1800},
    "1h": {"resolution": "1h", "days": 10, "step_sec": 3600},
    "4h": {"resolution": "4h", "days": 35, "step_sec": 14400},
    "1d": {"resolution": "1d", "days": 150, "step_sec": 86400},
}
STATE_FILE = ROOT / "algo_bot" / "state.json"
IST = timezone(timedelta(hours=5, minutes=30))

# Simple TTL in-memory cache so UI clicks feel instant and we respect rate limits
_CACHE: Dict[str, Tuple[float, Any]] = {}
_HTTP = requests.Session()
_HTTP.headers.update({"User-Agent": "LeverageRebooted/2.0"})


def _cache_get(key: str, ttl: float):
    hit = _CACHE.get(key)
    if hit and (time.time() - hit[0]) < ttl:
        return hit[1]
    return None


def _cache_set(key: str, val: Any):
    _CACHE[key] = (time.time(), val)
    return val


def _f(x, default: float = 0.0) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def _clean_num(val: Any, digits: Optional[int] = None):
    if val is None:
        return None
    try:
        v = float(val)
        if np.isnan(v) or np.isinf(v):
            return None
        return round(v, digits) if digits is not None else v
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Delta Exchange India Data Fetchers
# ---------------------------------------------------------------------------
def fetch_ticker(symbol: str) -> Dict[str, Any]:
    key = f"ticker:{symbol}"
    cached = _cache_get(key, 15.0)
    if cached is not None:
        return cached
    try:
        r = _HTTP.get(f"{DELTA}/v2/tickers/{symbol}", timeout=8)
        data = r.json().get("result", {}) if r.status_code == 200 else {}
        if data:
            return _cache_set(key, data)
    except Exception:
        pass
    return _CACHE.get(key, (0, {}))[1]


def fetch_candles(symbol: str, resolution: str, days: int) -> List[Dict[str, Any]]:
    key = f"candles:{symbol}:{resolution}:{days}"
    cached = _cache_get(key, 45.0)
    if cached is not None:
        return cached
    end = int(time.time())
    start = end - days * 86400
    try:
        r = _HTTP.get(
            f"{DELTA}/v2/history/candles",
            params={"resolution": resolution, "symbol": symbol, "start": start, "end": end},
            timeout=12,
        )
        raw = r.json() if r.status_code == 200 else {}
        rows = raw.get("result", []) if isinstance(raw, dict) else raw
        if isinstance(rows, list) and rows:
            ordered = list(reversed(rows))
            return _cache_set(key, ordered)
    except Exception:
        pass
    return _CACHE.get(key, (0, []))[1]


def fetch_oi_candles(symbol: str, days: int = 5) -> List[Dict[str, Any]]:
    key = f"oi:{symbol}:{days}"
    cached = _cache_get(key, 75.0)
    if cached is not None:
        return cached
    end = int(time.time())
    start = end - days * 86400
    try:
        r = _HTTP.get(
            f"{DELTA}/v2/history/candles",
            params={"resolution": "1h", "symbol": f"OI:{symbol}", "start": start, "end": end},
            timeout=10,
        )
        raw = r.json() if r.status_code == 200 else {}
        rows = raw.get("result", []) if isinstance(raw, dict) else raw
        if isinstance(rows, list) and rows:
            ordered = list(reversed(rows))
            return _cache_set(key, ordered)
    except Exception:
        pass
    return _CACHE.get(key, (0, []))[1]


def fetch_dvol_cached() -> Optional[float]:
    key = "dvol"
    cached = _cache_get(key, 300.0)
    if cached is not None:
        return cached
    try:
        val = fetch_dvol()
        if val is not None:
            return _cache_set(key, float(val))
    except Exception:
        pass
    return _CACHE.get(key, (0, None))[1]


def parse_ticker(symbol: str, raw: Dict[str, Any]) -> Dict[str, Any]:
    mark = _f(raw.get("mark_price") or raw.get("close"))
    spot = _f(raw.get("spot_price"))
    close = _f(raw.get("close") or mark)
    funding_pct = _f(raw.get("funding_rate")) if raw.get("funding_rate") is not None else None
    regime = funding_regime(funding_pct) if funding_pct is not None else "UNKNOWN"
    quotes = raw.get("quotes") or {}
    best_bid = _f(quotes.get("best_bid"))
    best_ask = _f(quotes.get("best_ask"))
    spread = best_ask - best_bid if best_ask > 0 and best_bid > 0 else None
    spread_bps = (spread / mark * 10000.0) if (spread is not None and mark > 0) else None
    oi_contracts = _f(raw.get("oi") or raw.get("oi_value"))
    oi_usd = _f(raw.get("oi_value_usd")) or (oi_contracts * mark if mark else 0.0)
    oi_rows = fetch_oi_candles(symbol, days=2)
    oi_chg_6h_pct = None
    if len(oi_rows) >= 7:
        a = _f(oi_rows[-7].get("close"))
        b = _f(oi_rows[-1].get("close"))
        if a > 0:
            oi_chg_6h_pct = round((b - a) / a * 100.0, 2)
    return {
        "symbol": symbol,
        "label": LABELS.get(symbol, symbol),
        "name": ASSET_NAMES.get(symbol, symbol),
        "mark_price": _clean_num(mark),
        "spot_price": _clean_num(spot),
        "basis_pct": _clean_num((mark - spot) / spot * 100.0, 4) if spot > 0 and mark > 0 else None,
        "close": _clean_num(close),
        "open": _clean_num(raw.get("open")),
        "high_24h": _clean_num(raw.get("high")),
        "low_24h": _clean_num(raw.get("low")),
        "change_24h_pct": _clean_num(raw.get("ltp_change_24h") or raw.get("mark_change_24h"), 2),
        "volume": _clean_num(raw.get("volume"), 2),
        "turnover_usd": _clean_num(raw.get("turnover_usd"), 0),
        "funding_rate_pct": _clean_num(funding_pct, 5),
        "funding_regime": regime,
        "funding_bias": REGIME_BIAS.get(regime, "Funding unknown"),
        "oi_contracts": _clean_num(oi_contracts, 2),
        "oi_usd": _clean_num(oi_usd, 0),
        "oi_chg_6h_pct": oi_chg_6h_pct,
        "best_bid": _clean_num(best_bid),
        "best_ask": _clean_num(best_ask),
        "bid_size": _clean_num(quotes.get("bid_size")),
        "ask_size": _clean_num(quotes.get("ask_size")),
        "spread_bps": _clean_num(spread_bps, 2),
        "partner": PAIR_MAP.get(symbol),
    }


# ---------------------------------------------------------------------------
# Technical Indicators & HYBRID Confluence Logic (mirrors leverage-rebooted)
# ---------------------------------------------------------------------------
def ema_series(values: np.ndarray, period: int) -> np.ndarray:
    c = np.asarray(values, dtype=float)
    if len(c) == 0:
        return np.array([])
    k = 2.0 / (period + 1.0)
    out = np.empty(len(c), dtype=float)
    out[0] = c[0]
    for i in range(1, len(c)):
        out[i] = c[i] * k + out[i - 1] * (1.0 - k)
    return out


def rsi_series(closes: np.ndarray, period: int = 14) -> List[Optional[float]]:
    c = np.asarray(closes, dtype=float)
    n = len(c)
    out: List[Optional[float]] = [None] * n
    if n < period + 1:
        return out
    d = np.diff(c)
    gains = np.where(d > 0, d, 0.0)
    losses = np.where(d < 0, -d, 0.0)
    avg_gain = float(np.mean(gains[:period]))
    avg_loss = float(np.mean(losses[:period]))
    if avg_loss < 1e-12:
        out[period] = 100.0 if avg_gain > 0 else 50.0
    else:
        out[period] = round(100.0 - 100.0 / (1.0 + avg_gain / avg_loss), 2)
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + float(gains[i])) / period
        avg_loss = (avg_loss * (period - 1) + float(losses[i])) / period
        if avg_loss < 1e-12:
            out[i + 1] = 100.0 if avg_gain > 0 else 50.0
        else:
            out[i + 1] = round(100.0 - 100.0 / (1.0 + avg_gain / avg_loss), 2)
    return out


def bollinger_series(closes: np.ndarray, period: int = 20, mult: float = 2.0):
    c = np.asarray(closes, dtype=float)
    n = len(c)
    mid: List[Optional[float]] = [None] * n
    upper: List[Optional[float]] = [None] * n
    lower: List[Optional[float]] = [None] * n
    for i in range(period - 1, n):
        w = c[i - period + 1 : i + 1]
        m = float(np.mean(w))
        sd = float(np.std(w))
        mid[i] = round(m, 4)
        upper[i] = round(m + mult * sd, 4)
        lower[i] = round(m - mult * sd, 4)
    return mid, upper, lower


def _tf_price_change(candles: List[Dict[str, Any]]) -> Optional[float]:
    if not candles or len(candles) < 2:
        return None
    a = _f(candles[-2].get("close"))
    b = _f(candles[-1].get("close"))
    if a <= 0:
        return None
    return float((b - a) / a * 100.0)


def _macd_bias(closes: np.ndarray) -> str:
    if len(closes) < 35:
        return "—"
    macd = ema_series(closes, 12) - ema_series(closes, 26)
    return "bull" if macd[-1] > float(np.mean(macd[-9:])) else "bear"


def _ma_ema_cross(closes: np.ndarray, lookback: int = 3) -> str:
    if len(closes) < 25:
        return "—"
    e9 = ema_series(closes, 9)
    e21 = ema_series(closes, 21)
    for i in range(-1, -lookback - 1, -1):
        if abs(i) >= len(e9) or abs(i - 1) >= len(e9):
            break
        prev = e9[i - 1] - e21[i - 1]
        curr = e9[i] - e21[i]
        if prev <= 0 and curr > 0:
            return "bull_cross"
        if prev >= 0 and curr < 0:
            return "bear_cross"
    if e9[-1] > e21[-1]:
        return "bull"
    if e9[-1] < e21[-1]:
        return "bear"
    return "—"


def _pvt_bias(closes: np.ndarray, volumes: np.ndarray, lookback: int = 6) -> str:
    if len(closes) < lookback + 2:
        return "—"
    pvt = np.zeros(len(closes))
    for i in range(1, len(closes)):
        prev = closes[i - 1]
        pvt[i] = pvt[i - 1] + (volumes[i] * ((closes[i] - prev) / prev) if prev > 0 else 0.0)
    slope = float(pvt[-1] - pvt[-lookback])
    avg_v = float(np.mean(volumes[-lookback:])) or 1.0
    norm = slope / avg_v
    if norm > 0.15:
        return "rising"
    if norm < -0.15:
        return "falling"
    return "flat"


def _volume_on_cross(volumes: np.ndarray, cross: str, avg_lookback: int = 20) -> str:
    if cross not in ("bull_cross", "bear_cross") or len(volumes) < avg_lookback + 2:
        return "—"
    vol_now = float(volumes[-1])
    avg_vol = float(np.mean(volumes[-(avg_lookback + 1) : -1])) or 1.0
    ratio = vol_now / avg_vol
    if ratio >= 1.5:
        return "strong"
    if ratio >= 1.0:
        return "normal"
    return "weak"


def _oi_bias(symbol: str, price_chg: Optional[float]) -> Tuple[str, str, Optional[float]]:
    oi_rows = fetch_oi_candles(symbol)
    if not oi_rows or len(oi_rows) < 5:
        return "—", "—", None
    closes = [_f(x.get("close") or x.get("oi")) for x in oi_rows]
    closes = [x for x in closes if x > 0]
    if len(closes) < 5:
        return "—", "—", None
    slope = closes[-1] - closes[0]
    avg = abs(sum(closes) / len(closes)) or 1.0
    norm = slope / avg
    oi_chg_pct = round((closes[-1] - closes[0]) / closes[0] * 100.0, 2) if closes[0] > 0 else None
    oi_dir = "rising" if norm > 0.008 else ("falling" if norm < -0.008 else "flat")
    if price_chg is None:
        return oi_dir, "—", oi_chg_pct
    if price_chg > 0.05 and oi_dir == "rising":
        return oi_dir, "strong_long", oi_chg_pct
    if price_chg < -0.05 and oi_dir == "rising":
        return oi_dir, "strong_short", oi_chg_pct
    if abs(price_chg) > 0.05 and oi_dir == "falling":
        return oi_dir, "weak", oi_chg_pct
    return oi_dir, "mixed", oi_chg_pct


def _trend_bias(closes: np.ndarray) -> str:
    if len(closes) < 20:
        return "—"
    px = float(closes[-1])
    sma20 = float(np.mean(closes[-20:]))
    sma50 = float(np.mean(closes[-50:])) if len(closes) >= 50 else float(np.mean(closes))
    if px > sma20 > sma50:
        return "bullish"
    if px < sma20 < sma50:
        return "bearish"
    return "mixed"


def _atr_val(candles: List[Dict[str, Any]], period: int = 14) -> Optional[float]:
    if not candles or len(candles) < period + 1:
        return None
    trs = []
    for i in range(1, len(candles)):
        h = _f(candles[i].get("high"))
        l = _f(candles[i].get("low"))
        pc = _f(candles[i - 1].get("close"))
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    if len(trs) < period:
        return None
    return float(sum(trs[-period:]) / period)


def _tech_score_parts(chg, rsi, trend, macd, cross="—", pvt="—", vol_conf="—", oi_conf="—", adx_val=None) -> int:
    score = 0
    if chg is not None:
        if chg > 0.15:
            score += 1
        elif chg < -0.15:
            score -= 1
    if rsi is not None:
        if rsi < 35:
            score += 1
        elif rsi > 65:
            score -= 1
    if trend == "bullish":
        score += 1
    elif trend == "bearish":
        score -= 1
    if macd == "bull":
        score += 1
    elif macd == "bear":
        score -= 1
    if cross == "bull_cross":
        score += 2
    elif cross == "bear_cross":
        score -= 2
    elif cross == "bull":
        score += 1
    elif cross == "bear":
        score -= 1
    if pvt == "rising":
        score += 1
    elif pvt == "falling":
        score -= 1
    if cross in ("bull_cross", "bear_cross"):
        if vol_conf == "strong":
            score += 1 if "bull" in cross else -1
        elif vol_conf == "weak":
            score -= 1 if "bull" in cross else 1
    if oi_conf == "strong_long":
        score += 2
    elif oi_conf == "strong_short":
        score -= 2
    elif oi_conf == "weak":
        score -= 1
    if adx_val is not None:
        if adx_val > 25:
            if score > 0:
                score += 1
            elif score < 0:
                score -= 1
        elif adx_val < 18:
            score = int(score * 0.4)
    return score


def _tech_decision(score: int, tf: Optional[str] = None, adx_val: Optional[float] = None) -> str:
    thresh_long = 3
    thresh_short = -2
    if adx_val is not None and adx_val < 18:
        thresh_long = 5
        thresh_short = -4
    if score <= thresh_short:
        return "SHORT"
    if score >= thresh_long:
        return "LONG"
    if score >= 2 and tf == "4h" and (adx_val is None or adx_val >= 18):
        return "LONG"
    return "HOLD"


def _confidence_pct(score: int, cross="—", vol_conf="—", oi_conf="—", side="HOLD", tf=None, adx_val=None) -> int:
    base = int(24 + abs(int(score)) * 11.0)
    if cross in ("bull_cross", "bear_cross"):
        base += 5
        if vol_conf == "strong":
            base += 5
        elif vol_conf == "weak":
            base -= 3
    if oi_conf in ("strong_long", "strong_short"):
        base += 7
    elif oi_conf == "weak":
        base -= 4
    if side == "SHORT":
        base += 10
        if tf == "4h":
            base += 8
        elif tf == "1h":
            base += 4
        elif tf == "15m":
            base -= 2
    elif side == "LONG":
        base -= 6
        if tf == "4h":
            base += 5
        elif tf == "15m":
            base -= 8
        elif tf == "1h":
            base -= 2
    if adx_val is not None and adx_val > 25:
        base += 4
    return max(12, min(96, base))


def _ema_mtf_detail(symbol: str) -> Dict[str, Any]:
    details = []
    dirs = []
    for tf in EMA_MTF_TFS:
        candles = fetch_candles(symbol, tf["resolution"], tf["days"])
        if not candles or len(candles) < 25:
            b = "—"
        else:
            closes = np.asarray([_f(x["close"]) for x in candles], dtype=float)
            b = _ma_ema_cross(closes)
        details.append({"tf": tf["key"], "bias": b})
        if b in ("bull_cross", "bull"):
            dirs.append("bull")
        elif b in ("bear_cross", "bear"):
            dirs.append("bear")
        else:
            dirs.append("flat")
    bull_n = dirs.count("bull")
    bear_n = dirs.count("bear")
    total = len(dirs)
    if bull_n >= 3:
        label = f"BULL {bull_n}/{total}"
    elif bear_n >= 3:
        label = f"BEAR {bear_n}/{total}"
    elif bull_n == 0 and bear_n == 0:
        label = "FLAT"
    else:
        label = f"MIXED {bull_n}B/{bear_n}S"
    return {"label": label, "bull": bull_n, "bear": bear_n, "total": total, "tfs": details}


def _partner_side(partner_symbol: Optional[str], tf_key: str) -> str:
    if not partner_symbol:
        return "HOLD"
    cfg = CONF_TFS[tf_key]
    candles = fetch_candles(partner_symbol, cfg["resolution"], cfg["days"])
    if not candles or len(candles) < 20:
        return "HOLD"
    closes = np.asarray([_f(x["close"]) for x in candles], dtype=float)
    volumes = np.asarray([_f(x.get("volume")) for x in candles], dtype=float)
    highs = np.asarray([_f(x["high"]) for x in candles], dtype=float)
    lows = np.asarray([_f(x["low"]) for x in candles], dtype=float)
    chg = _tf_price_change(candles)
    r_seq = rsi_series(closes)
    rsi = r_seq[-1]
    trend = _trend_bias(closes)
    macd = _macd_bias(closes)
    cross = _ma_ema_cross(closes)
    pvt = _pvt_bias(closes, volumes)
    vol_conf = _volume_on_cross(volumes, cross)
    _, oi_conf, _ = _oi_bias(partner_symbol, chg)
    adx_val = compute_adx_fast(highs, lows, closes) if len(closes) > 20 else None
    raw = _tech_score_parts(chg, rsi, trend, macd, cross, pvt, vol_conf, oi_conf, adx_val=adx_val)
    return _tech_decision(raw, tf=cfg["label"], adx_val=adx_val)


def build_tf_row(symbol: str, tf_key: str, ema_mtf_label: str) -> Dict[str, Any]:
    cfg = CONF_TFS[tf_key]
    candles = fetch_candles(symbol, cfg["resolution"], cfg["days"])
    if not candles or len(candles) < 20:
        return {"tf": tf_key, "side": "HOLD", "confidence": 0, "error": "insufficient data"}
    closes = np.asarray([_f(x["close"]) for x in candles], dtype=float)
    volumes = np.asarray([_f(x.get("volume")) for x in candles], dtype=float)
    highs = np.asarray([_f(x["high"]) for x in candles], dtype=float)
    lows = np.asarray([_f(x["low"]) for x in candles], dtype=float)

    chg = _tf_price_change(candles)
    rsi = rsi_series(closes)[-1]
    trend = _trend_bias(closes)
    macd = _macd_bias(closes)
    cross = _ma_ema_cross(closes)
    pvt = _pvt_bias(closes, volumes)
    vol_conf = _volume_on_cross(volumes, cross)
    oi_dir, oi_conf, oi_chg_pct = _oi_bias(symbol, chg)

    adx_val, plus_di, minus_di = adx_di_from_candles(candles)
    if adx_val is None and len(closes) > 20:
        adx_val = float(compute_adx_fast(highs, lows, closes))
    adx_strength = "strong" if (adx_val is not None and adx_val > 25) else ("mod" if (adx_val is not None and adx_val > 18) else "weak")

    raw_score = _tech_score_parts(chg, rsi, trend, macd, cross, pvt, vol_conf, oi_conf, adx_val=adx_val)
    side = _tech_decision(raw_score, tf=cfg["label"], adx_val=adx_val)
    conf_pct = _confidence_pct(raw_score, cross, vol_conf, oi_conf, side=side, tf=cfg["label"], adx_val=adx_val)

    last_price = float(closes[-1])
    atr_v = _atr_val(candles)
    target_price = None
    target_move_pct = None
    stop_price = None
    if atr_v and atr_v > 0 and side in ("LONG", "SHORT"):
        if side == "LONG":
            target_price = round(last_price + atr_v * 1.8, 2 if last_price > 10 else 4)
            stop_price = round(last_price - atr_v * 1.2, 2 if last_price > 10 else 4)
            target_move_pct = round((target_price - last_price) / last_price * 100.0, 2)
        else:
            target_price = round(last_price - atr_v * 1.8, 2 if last_price > 10 else 4)
            stop_price = round(last_price + atr_v * 1.2, 2 if last_price > 10 else 4)
            target_move_pct = round((target_price - last_price) / last_price * 100.0, 2)

    partner = PAIR_MAP.get(symbol)
    p_side = _partner_side(partner, tf_key) if partner else "HOLD"
    if not partner:
        pair_align = "—"
    elif side == "HOLD" or p_side == "HOLD":
        pair_align = "NEUTRAL"
    elif side == p_side:
        pair_align = "ALIGN"
    else:
        pair_align = "CONFLICT"

    reg = classify_regime(highs, lows, closes)
    sq = squeeze_handoff(highs, lows, closes)
    fc = forecast_from_ohlcv(candles, steps=4)
    vol_z = float(volume_zscore(volumes, period=20)) if len(volumes) >= 20 else 0.0

    return {
        "tf": cfg["label"],
        "price": _clean_num(last_price, 2 if last_price > 10 else 4),
        "chg_pct": _clean_num(chg, 2),
        "rsi": _clean_num(rsi, 1),
        "trend": trend,
        "macd": macd,
        "ema_cross": cross,
        "ema_mtf": ema_mtf_label,
        "pvt": pvt,
        "vol_conf": vol_conf,
        "vol_zscore": _clean_num(vol_z, 2),
        "oi_dir": oi_dir,
        "oi_conf": oi_conf,
        "oi_chg_pct": oi_chg_pct,
        "adx": _clean_num(adx_val, 1),
        "plus_di": _clean_num(plus_di, 1),
        "minus_di": _clean_num(minus_di, 1),
        "adx_strength": adx_strength,
        "score": raw_score,
        "side": side,
        "pair_align": pair_align,
        "partner_symbol": partner,
        "partner_side": p_side,
        "confidence": conf_pct,
        "atr": _clean_num(atr_v, 2 if (atr_v or 0) > 1 else 4),
        "target": target_price,
        "stop": stop_price,
        "move_pct": target_move_pct,
        "regime": {
            "state": reg.get("regime"),
            "detail": reg.get("detail"),
            "atr_ratio": _clean_num(reg.get("atr_ratio"), 2),
        },
        "squeeze": sq,
        "forecast": {
            "point": _clean_num(fc["point_forecast"], 2 if last_price > 10 else 4),
            "chg_pct": _clean_num(fc["chg_pct"], 2),
            "bias": fc["bias"],
            "steps": [_clean_num(x, 2 if last_price > 10 else 4) for x in fc["forecast"]],
        }
        if fc
        else None,
    }


def _compute_paper_analytics(live_prices: Dict[str, float]) -> Dict[str, Any]:
    if not STATE_FILE.exists():
        return {"open_trades": [], "history": [], "signals": [], "stats": {}, "equity_curve": []}
    try:
        state = json.loads(STATE_FILE.read_text())
    except Exception:
        return {"open_trades": [], "history": [], "signals": [], "stats": {}, "equity_curve": []}

    raw_open = state.get("open_trades", [])
    if isinstance(raw_open, dict):
        raw_open = list(raw_open.values())
    history = state.get("history", []) or []
    signals = state.get("last_signals", []) or []

    # Enrich open trades with live unrealized PnL
    open_enriched = []
    total_unrealized_pct = 0.0
    for t in raw_open:
        if not isinstance(t, dict):
            continue
        sym = t.get("symbol", "")
        entry = _f(t.get("entry"))
        live = live_prices.get(sym, entry)
        side = str(t.get("side") or "").upper()
        if entry > 0 and live > 0:
            if side == "LONG":
                upnl_pct = (live - entry) / entry * 100.0
            elif side == "SHORT":
                upnl_pct = (entry - live) / entry * 100.0
            else:
                upnl_pct = 0.0
        else:
            upnl_pct = 0.0
        total_unrealized_pct += upnl_pct
        open_enriched.append(
            {
                "symbol": sym,
                "tf": t.get("tf"),
                "side": side,
                "entry": _clean_num(entry, 3 if entry < 200 else 2),
                "live_price": _clean_num(live, 3 if live < 200 else 2),
                "stop_loss": _clean_num(t.get("stop_loss"), 3 if entry < 200 else 2),
                "take_profit": _clean_num(t.get("take_profit"), 3 if entry < 200 else 2),
                "qty": _clean_num(t.get("qty_btc"), 5),
                "confidence": _clean_num(_f(t.get("confidence")) * 100.0, 1) if t.get("confidence") is not None else None,
                "entry_style": t.get("entry_style"),
                "trial": bool(t.get("trial")),
                "opened_at": t.get("opened_at"),
                "unrealized_pnl_pct": round(upnl_pct, 2),
            }
        )

    # Compute closed trade analytics
    total = len(history)
    wins = 0
    gross_win = 0.0
    gross_loss = 0.0
    cum_pnl = 0.0
    peak = 0.0
    max_dd = 0.0
    best = None
    worst = None
    by_symbol: Dict[str, Dict[str, Any]] = {}
    by_tf: Dict[str, Dict[str, Any]] = {}
    by_exit: Dict[str, int] = {}
    equity_curve = []

    for idx, t in enumerate(history):
        if not isinstance(t, dict):
            continue
        pnl = _f(t.get("pnl_pct"))
        is_win = bool(t.get("win")) or pnl > 0
        cum_pnl += pnl
        if cum_pnl > peak:
            peak = cum_pnl
        dd = peak - cum_pnl
        if dd > max_dd:
            max_dd = dd

        if is_win:
            wins += 1
            gross_win += pnl
        else:
            gross_loss += abs(pnl)

        if best is None or pnl > best["pnl_pct"]:
            best = {"symbol": t.get("symbol"), "tf": t.get("tf"), "side": t.get("side"), "pnl_pct": round(pnl, 2)}
        if worst is None or pnl < worst["pnl_pct"]:
            worst = {"symbol": t.get("symbol"), "tf": t.get("tf"), "side": t.get("side"), "pnl_pct": round(pnl, 2)}

        sym = t.get("symbol", "?")
        by_symbol.setdefault(sym, {"symbol": sym, "trades": 0, "wins": 0, "pnl_pct": 0.0})
        by_symbol[sym]["trades"] += 1
        by_symbol[sym]["wins"] += 1 if is_win else 0
        by_symbol[sym]["pnl_pct"] += pnl

        tf = t.get("tf") or t.get("timeframe") or "?"
        by_tf.setdefault(tf, {"tf": tf, "trades": 0, "wins": 0, "pnl_pct": 0.0})
        by_tf[tf]["trades"] += 1
        by_tf[tf]["wins"] += 1 if is_win else 0
        by_tf[tf]["pnl_pct"] += pnl

        reason = t.get("exit_reason") or "unknown"
        by_exit[reason] = by_exit.get(reason, 0) + 1

        equity_curve.append(
            {
                "i": idx + 1,
                "t": (t.get("closed_at") or "")[:10],
                "cum_pnl_pct": round(cum_pnl, 2),
                "symbol": sym,
                "pnl_pct": round(pnl, 2),
            }
        )

    sym_list = []
    for v in by_symbol.values():
        v["win_rate"] = round(v["wins"] / max(v["trades"], 1) * 100.0, 1)
        v["pnl_pct"] = round(v["pnl_pct"], 2)
        sym_list.append(v)
    sym_list.sort(key=lambda x: x["pnl_pct"], reverse=True)

    tf_list = []
    for v in by_tf.values():
        v["win_rate"] = round(v["wins"] / max(v["trades"], 1) * 100.0, 1)
        v["pnl_pct"] = round(v["pnl_pct"], 2)
        tf_list.append(v)

    losses = total - wins
    avg_win = gross_win / wins if wins else 0.0
    avg_loss = gross_loss / losses if losses else 0.0
    profit_factor = gross_win / gross_loss if gross_loss > 0 else None

    recent = []
    for t in reversed(history[-40:]):
        if not isinstance(t, dict):
            continue
        entry = _f(t.get("entry"))
        exit_p = _f(t.get("exit") or t.get("exit_price"))
        recent.append(
            {
                "symbol": t.get("symbol"),
                "tf": t.get("tf") or t.get("timeframe"),
                "side": t.get("side"),
                "entry": _clean_num(entry, 3 if entry < 200 else 2),
                "exit_price": _clean_num(exit_p, 3 if exit_p < 200 else 2),
                "pnl_pct": _clean_num(t.get("pnl_pct"), 2),
                "win": bool(t.get("win")),
                "exit_reason": t.get("exit_reason"),
                "closed_at": t.get("closed_at"),
            }
        )

    return {
        "last_run_utc": state.get("last_run_utc"),
        "last_run_source": state.get("last_run_source"),
        "config": {
            "account_inr": getattr(bot_config, "ACCOUNT_INR", 15000.0),
            "leverage": getattr(bot_config, "LEVERAGE", 10.0),
            "usd_inr": getattr(bot_config, "USD_INR", 88.0),
            "risk_pct": getattr(bot_config, "RISK_FRACTION", 0.01) * 100.0,
        },
        "stats": {
            "total_trades": total,
            "wins": wins,
            "losses": losses,
            "win_rate": round(wins / max(total, 1) * 100.0, 1),
            "cum_pnl_pct": round(cum_pnl, 2),
            "max_drawdown_pct": round(max_dd, 2),
            "profit_factor": _clean_num(profit_factor, 2),
            "avg_win_pct": round(avg_win, 2),
            "avg_loss_pct": round(avg_loss, 2),
            "open_unrealized_pct": round(total_unrealized_pct, 2),
            "best_trade": best,
            "worst_trade": worst,
        },
        "by_symbol": sym_list,
        "by_tf": tf_list,
        "by_exit": by_exit,
        "equity_curve": equity_curve,
        "open_trades": open_enriched,
        "recent_history": recent,
        "signals": signals,
    }


# ---------------------------------------------------------------------------
# FastAPI App & Routes
# ---------------------------------------------------------------------------
app = FastAPI(title="Leverage Rebooted Signal Terminal", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConfluenceRequest(BaseModel):
    funding_pct: Optional[float] = None
    rsi: Optional[float] = None
    long_share_pct: Optional[float] = None
    oi_chg_pct: Optional[float] = None
    price_chg_pct: Optional[float] = None
    cluster_above: Optional[float] = None
    cluster_below: Optional[float] = None
    pa_long: bool = False
    pa_short: bool = False


class PositionSizeRequest(BaseModel):
    equity: float = Field(gt=0)
    currency: str = "INR"
    usd_inr: float = Field(default=88.0, gt=0)
    risk_pct: float = Field(default=1.0, gt=0, le=20)
    entry: float = Field(gt=0)
    stop: float = Field(gt=0)
    target: Optional[float] = None
    leverage: float = Field(default=10.0, ge=1.0, le=125.0)


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"),
        "session": session_label(),
        "assets": ASSETS,
    }


@app.get("/api/overview")
def api_overview():
    def _load_asset(sym: str):
        tk = parse_ticker(sym, fetch_ticker(sym))
        h1 = fetch_candles(sym, "1h", 7)
        sq = None
        reg = None
        side_1h = "HOLD"
        conf_1h = 0
        rsi_1h = None
        adx_1h = None
        if h1 and len(h1) >= 30:
            closes = np.asarray([_f(x["close"]) for x in h1], dtype=float)
            highs = np.asarray([_f(x["high"]) for x in h1], dtype=float)
            lows = np.asarray([_f(x["low"]) for x in h1], dtype=float)
            vols = np.asarray([_f(x.get("volume")) for x in h1], dtype=float)
            sq = squeeze_handoff(highs, lows, closes)
            reg = classify_regime(highs, lows, closes)
            chg = _tf_price_change(h1)
            rsi_1h = rsi_series(closes)[-1]
            adx_1h = float(compute_adx_fast(highs, lows, closes))
            trend = _trend_bias(closes)
            macd = _macd_bias(closes)
            cross = _ma_ema_cross(closes)
            pvt = _pvt_bias(closes, vols)
            vol_c = _volume_on_cross(vols, cross)
            _, oi_c, _ = _oi_bias(sym, chg)
            score = _tech_score_parts(chg, rsi_1h, trend, macd, cross, pvt, vol_c, oi_c, adx_val=adx_1h)
            side_1h = _tech_decision(score, tf="1h", adx_val=adx_1h)
            conf_1h = _confidence_pct(score, cross, vol_c, oi_c, side=side_1h, tf="1h", adx_val=adx_1h)
        tk.update(
            {
                "side_1h": side_1h,
                "confidence_1h": conf_1h,
                "rsi_1h": _clean_num(rsi_1h, 1),
                "adx_1h": _clean_num(adx_1h, 1),
                "regime": reg.get("regime") if reg else None,
                "squeeze": bool(sq.get("squeeze")) if sq else False,
                "handoff": bool(sq.get("handoff")) if sq else False,
                "squeeze_direction": sq.get("direction") if sq else None,
                "squeeze_reason": sq.get("reason") if sq else None,
                "atr_ratio": _clean_num(sq.get("atr_ratio"), 2) if sq else None,
            }
        )
        return tk

    with ThreadPoolExecutor(max_workers=5) as ex:
        items = list(ex.map(_load_asset, ASSETS))
    dvol = fetch_dvol_cached()
    return {
        "updated_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"),
        "session": session_label(),
        "dvol": _clean_num(dvol, 1),
        "vol_bucket": vol_bucket(dvol) if dvol is not None else "unknown",
        "assets": items,
    }


@app.get("/api/analysis/{symbol}")
def api_analysis(symbol: str):
    symbol = symbol.upper()
    if symbol not in ASSETS:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {symbol}")

    ticker = parse_ticker(symbol, fetch_ticker(symbol))
    ema_mtf = _ema_mtf_detail(symbol)
    rows = [build_tf_row(symbol, tf, ema_mtf["label"]) for tf in ("15m", "1h", "4h")]

    longs = sum(1 for r in rows if r.get("side") == "LONG")
    shorts = sum(1 for r in rows if r.get("side") == "SHORT")
    holds = len(rows) - longs - shorts
    bias_4h = next((r["side"] for r in rows if r.get("tf") == "4h"), "HOLD")
    aligned = sum(1 for r in rows if bias_4h != "HOLD" and r.get("side") == bias_4h)

    # Structure levels + entry plan on 1h candles
    h1 = fetch_candles(symbol, "1h", 10)
    structure = None
    entry_plan_long = None
    entry_plan_short = None
    pivots = None
    weighted_sig = None
    if h1 and len(h1) >= 40:
        highs = np.asarray([_f(x["high"]) for x in h1], dtype=float)
        lows = np.asarray([_f(x["low"]) for x in h1], dtype=float)
        closes = np.asarray([_f(x["close"]) for x in h1], dtype=float)
        live_px = ticker.get("mark_price") or float(closes[-1])
        atr_1h = _atr_val(h1) or (live_px * 0.005)
        atr_pct = atr_1h / live_px if live_px > 0 else 0.005
        lv = structure_levels(highs, lows, closes)
        p, r1, s1 = classic_pivots(highs, lows, closes)
        pivots = {
            "pivot": _clean_num(p, 2 if p > 10 else 4),
            "r1": _clean_num(r1, 2 if r1 > 10 else 4),
            "s1": _clean_num(s1, 2 if s1 > 10 else 4),
        }
        pos_pct = (live_px - lv["support"]) / lv["width"] * 100.0 if lv["width"] > 0 else 50.0
        structure = {
            "support": _clean_num(lv["support"], 2 if live_px > 10 else 4),
            "resistance": _clean_num(lv["resistance"], 2 if live_px > 10 else 4),
            "mid": _clean_num(lv["mid"], 2 if live_px > 10 else 4),
            "width": _clean_num(lv["width"], 2 if live_px > 10 else 4),
            "range_pos_pct": round(max(0.0, min(100.0, pos_pct)), 1),
            "pivots": pivots,
        }
        entry_plan_long = plan_entry("LONG", highs, lows, closes, live_px, atr_pct)
        entry_plan_short = plan_entry("SHORT", highs, lows, closes, live_px, atr_pct)
        try:
            weighted_sig = generate_signal(closes)
            if isinstance(weighted_sig, dict) and "forecast" in weighted_sig:
                fc_sub = weighted_sig["forecast"]
                if isinstance(fc_sub, dict):
                    weighted_sig = {
                        k: v
                        for k, v in weighted_sig.items()
                        if k != "forecast"
                    }
                    weighted_sig["forecast_bias"] = fc_sub.get("bias")
                    weighted_sig["forecast_chg_pct"] = _clean_num(fc_sub.get("chg_pct"), 2)
        except Exception:
            weighted_sig = None

    row_1h = next((r for r in rows if r.get("tf") == "1h"), {})
    confluence = run_confluence(
        funding_pct=ticker.get("funding_rate_pct"),
        rsi=row_1h.get("rsi"),
        oi_chg_pct=ticker.get("oi_chg_6h_pct"),
        price_chg_pct=row_1h.get("chg_pct"),
    )

    return {
        "updated_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"),
        "session": session_label(),
        "ticker": ticker,
        "ema_mtf": ema_mtf,
        "rows": rows,
        "summary": {
            "longs": longs,
            "shorts": shorts,
            "holds": holds,
            "bias_4h": bias_4h,
            "aligned_count": aligned,
            "align_text": f"{aligned}/3 ALIGN {bias_4h}" if bias_4h != "HOLD" else "NO 4H BIAS",
        },
        "structure": structure,
        "entry_plans": {"LONG": entry_plan_long, "SHORT": entry_plan_short},
        "weighted_signal": weighted_sig,
        "confluence": confluence,
    }


@app.get("/api/chart/{symbol}")
def api_chart(symbol: str, tf: str = Query("1h")):
    symbol = symbol.upper()
    if symbol not in ASSETS:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {symbol}")
    cfg = CHART_TFS.get(tf) or CHART_TFS["1h"]
    candles = fetch_candles(symbol, cfg["resolution"], cfg["days"])
    if not candles:
        raise HTTPException(status_code=503, detail="No candle data returned from Delta Exchange")

    times = [int(x.get("time") or x.get("timestamp") or 0) for x in candles]
    opens = [_f(x.get("open")) for x in candles]
    highs = [_f(x.get("high")) for x in candles]
    lows = [_f(x.get("low")) for x in candles]
    closes = np.asarray([_f(x.get("close")) for x in candles], dtype=float)
    volumes = [_f(x.get("volume")) for x in candles]

    e9 = ema_series(closes, 9).tolist()
    e21 = ema_series(closes, 21).tolist()
    bb_mid, bb_upper, bb_lower = bollinger_series(closes, period=20, mult=2.0)
    rsi = rsi_series(closes, period=14)

    fc_raw = forecast_from_ohlcv(candles, steps=6)
    forecast_points = None
    if fc_raw and times:
        last_t = times[-1]
        step = cfg["step_sec"]
        forecast_points = {
            "times": [last_t + step * (i + 1) for i in range(len(fc_raw["forecast"]))],
            "mid": [round(float(x), 4) for x in fc_raw["forecast"]],
            "upper": [round(float(x), 4) for x in fc_raw["upper_band"]],
            "lower": [round(float(x), 4) for x in fc_raw["lower_band"]],
            "bias": fc_raw["bias"],
            "chg_pct": round(float(fc_raw["chg_pct"]), 2),
        }

    lv = None
    if len(closes) >= 40:
        slv = structure_levels(np.asarray(highs), np.asarray(lows), closes)
        lv = {
            "support": _clean_num(slv["support"], 4),
            "resistance": _clean_num(slv["resistance"], 4),
            "mid": _clean_num(slv["mid"], 4),
        }

    ticker = parse_ticker(symbol, fetch_ticker(symbol))
    return {
        "symbol": symbol,
        "label": LABELS.get(symbol, symbol),
        "tf": tf,
        "count": len(candles),
        "funding_rate_pct": ticker.get("funding_rate_pct"),
        "funding_regime": ticker.get("funding_regime"),
        "candles": [
            {
                "t": times[i],
                "o": opens[i],
                "h": highs[i],
                "l": lows[i],
                "c": float(closes[i]),
                "v": volumes[i],
            }
            for i in range(len(candles))
        ],
        "ema9": [round(x, 4) for x in e9],
        "ema21": [round(x, 4) for x in e21],
        "bb_mid": bb_mid,
        "bb_upper": bb_upper,
        "bb_lower": bb_lower,
        "rsi": rsi,
        "structure": lv,
        "forecast": forecast_points,
    }


@app.post("/api/confluence")
def api_confluence(req: ConfluenceRequest):
    return run_confluence(
        funding_pct=req.funding_pct,
        rsi=req.rsi,
        long_share_pct=req.long_share_pct,
        oi_chg_pct=req.oi_chg_pct,
        price_chg_pct=req.price_chg_pct,
        cluster_above=req.cluster_above,
        cluster_below=req.cluster_below,
        pa_long=req.pa_long,
        pa_short=req.pa_short,
    )


@app.post("/api/position-size")
def api_position_size(req: PositionSizeRequest):
    equity_usd = req.equity / req.usd_inr if req.currency.upper() == "INR" else req.equity
    res = position_size(equity_usd, req.risk_pct, req.entry, req.stop, req.leverage)
    if res.get("error"):
        return res
    qty = res["notional"] / req.entry if req.entry > 0 else 0.0
    side = "LONG" if req.entry > req.stop else "SHORT"
    rr = None
    reward_usd = None
    if req.target is not None and req.target > 0:
        risk_dist = abs(req.entry - req.stop)
        reward_dist = (req.target - req.entry) if side == "LONG" else (req.entry - req.target)
        if risk_dist > 0 and reward_dist > 0:
            rr = round(reward_dist / risk_dist, 2)
            reward_usd = round(res["risk_usd"] * rr, 2)
    liq_price = (
        req.entry * (1.0 - 1.0 / req.leverage)
        if side == "LONG"
        else req.entry * (1.0 + 1.0 / req.leverage)
    )
    res.update(
        {
            "side": side,
            "currency": req.currency.upper(),
            "usd_inr": req.usd_inr,
            "equity_usd": round(equity_usd, 2),
            "risk_inr": round(res["risk_usd"] * req.usd_inr, 2),
            "notional_inr": round(res["notional"] * req.usd_inr, 2),
            "margin_inr": round(res["margin"] * req.usd_inr, 2),
            "qty": round(qty, 6),
            "liq_price_approx": round(liq_price, 2 if req.entry > 10 else 4),
            "rr": rr,
            "reward_usd": reward_usd,
            "reward_inr": round(reward_usd * req.usd_inr, 2) if reward_usd is not None else None,
        }
    )
    return res


@app.get("/api/paper-trading")
def api_paper_trading():
    live_prices = {}
    for sym in ("BTCUSD", "ETHUSD", "SOLUSD"):
        tk = fetch_ticker(sym)
        px = _f(tk.get("mark_price") or tk.get("close"))
        if px > 0:
            live_prices[sym] = px
    return _compute_paper_analytics(live_prices)


# Serve static frontend
WEB_DIR = ROOT / "web"
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/")
def serve_index():
    idx = WEB_DIR / "index.html"
    if not idx.exists():
        raise HTTPException(status_code=404, detail="web/index.html missing")
    return FileResponse(str(idx))


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("server:app", host="0.0.0.0", port=port, reload=False)
