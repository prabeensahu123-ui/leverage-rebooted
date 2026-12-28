"""Leverage Signal — Upgraded Streamlit Dashboard (standalone, no exec loader)
Includes:
- HYBRID + PairAlign + EMA_MTF + ADX regime filter (<18 dampen, >25 boost) + 4h bias hierarchy
- Funding rate, funding regime, OI, and 24h change header metrics
- Interactive Plotly chart with TF selector (15m/30m/1h/4h/1d), EMA9/21,
  Bollinger Bands (20,2), colored volume bars, and RSI(14) subplot
- Squeeze Scanner & Structure S/R levels
- Paper trading state with live unrealized PnL
"""
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import numpy as np
import requests
import streamlit as st

_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

try:
    from algo_bot.notifier import is_configured as tg_configured
    from algo_bot.notifier import send_message
except Exception:
    def send_message(_t):
        return False

    def tg_configured():
        return False

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    HAS_PLOTLY = True
except Exception:
    HAS_PLOTLY = False

try:
    from features import adx as compute_adx
except Exception:
    compute_adx = None

try:
    from funding_confluence import REGIME_BIAS, funding_regime
except Exception:
    funding_regime = None
    REGIME_BIAS = {}

try:
    from squeeze_scanner import squeeze_handoff
except Exception:
    squeeze_handoff = None

try:
    from structure_entry import structure_levels
except Exception:
    structure_levels = None

st.set_page_config(page_title="Leverage Signal", layout="wide", initial_sidebar_state="collapsed")

IST = timezone(timedelta(hours=5, minutes=30))
DELTA = "https://api.india.delta.exchange"
ASSETS = ["BTCUSD", "ETHUSD", "SOLUSD", "XAUTUSD", "PAXGUSD"]
LABELS = {"BTCUSD": "BTC", "ETHUSD": "ETH", "SOLUSD": "SOL", "XAUTUSD": "XAUT", "PAXGUSD": "PAXG"}
PAIR_MAP = {"BTCUSD": "ETHUSD", "ETHUSD": "BTCUSD", "XAUTUSD": "PAXGUSD", "PAXGUSD": "XAUTUSD"}
STATE_FILE = os.path.join(_ROOT, "algo_bot", "state.json")

CONF_TFS = {
    "15m": {"resolution": "15m", "days": 5, "label": "15m"},
    "1h": {"resolution": "1h", "days": 7, "label": "1h"},
    "4h": {"resolution": "4h", "days": 30, "label": "4h"},
}
CHART_TFS = {
    "15m": 4,
    "30m": 7,
    "1h": 10,
    "4h": 35,
    "1d": 150,
}
EMA_MTF_TFS = [
    {"key": "15m", "resolution": "15m", "days": 5},
    {"key": "30m", "resolution": "30m", "days": 7},
    {"key": "1h", "resolution": "1h", "days": 7},
    {"key": "4h", "resolution": "4h", "days": 30},
]


def now_ist():
    return datetime.now(IST)


@st.cache_data(ttl=20, show_spinner=False)
def fetch_ticker(s):
    try:
        return requests.get(f"{DELTA}/v2/tickers/{s}", timeout=8).json().get("result", {})
    except Exception:
        return {}


@st.cache_data(ttl=60, show_spinner=False)
def fetch_candles(s, res, days):
    end = int(time.time())
    start = end - days * 86400
    try:
        r = requests.get(
            f"{DELTA}/v2/history/candles",
            params={"resolution": res, "symbol": s, "start": start, "end": end},
            timeout=15,
        ).json()
        rows = r.get("result", []) if isinstance(r, dict) else r
        return list(reversed(rows)) if isinstance(rows, list) else []
    except Exception:
        return []


@st.cache_data(ttl=90, show_spinner=False)
def fetch_oi_candles(symbol, days=5):
    end = int(time.time())
    start = end - days * 86400
    try:
        r = requests.get(
            f"{DELTA}/v2/history/candles",
            params={"resolution": "1h", "symbol": f"OI:{symbol}", "start": start, "end": end},
            timeout=12,
        ).json()
        rows = r.get("result", []) if isinstance(r, dict) else r
        return list(reversed(rows)) if isinstance(rows, list) else []
    except Exception:
        return []


def load_paper_state():
    if not os.path.exists(STATE_FILE):
        return {"open_trades": [], "history": []}
    try:
        with open(STATE_FILE) as f:
            stt = json.load(f)
        ot = stt.get("open_trades", [])
        if isinstance(ot, dict):
            ot = list(ot.values()) if ot else []
        stt["open_trades"] = ot
        stt.setdefault("history", [])
        return stt
    except Exception:
        return {"open_trades": [], "history": []}


def _ema_series(closes, period):
    if closes is None or len(closes) < period:
        return None
    c = np.asarray(closes, dtype=float)
    k = 2.0 / (period + 1.0)
    out = np.empty(len(c))
    out[0] = c[0]
    for i in range(1, len(c)):
        out[i] = c[i] * k + out[i - 1] * (1.0 - k)
    return out


def rsi_series(closes, period=14):
    c = np.asarray(closes, dtype=float)
    n = len(c)
    out = [None] * n
    if n < period + 1:
        return out
    d = np.diff(c)
    gains = np.where(d > 0, d, 0.0)
    losses = np.where(d < 0, -d, 0.0)
    ag = float(np.mean(gains[:period]))
    al = float(np.mean(losses[:period]))
    out[period] = 100.0 if al < 1e-12 and ag > 0 else (50.0 if al < 1e-12 else 100.0 - 100.0 / (1.0 + ag / al))
    for i in range(period, len(gains)):
        ag = (ag * (period - 1) + float(gains[i])) / period
        al = (al * (period - 1) + float(losses[i])) / period
        out[i + 1] = 100.0 if al < 1e-12 and ag > 0 else (50.0 if al < 1e-12 else 100.0 - 100.0 / (1.0 + ag / al))
    return out


def bollinger_bands(closes, period=20, mult=2.0):
    c = np.asarray(closes, dtype=float)
    n = len(c)
    mid, upper, lower = [None] * n, [None] * n, [None] * n
    for i in range(period - 1, n):
        w = c[i - period + 1 : i + 1]
        m = float(np.mean(w))
        sd = float(np.std(w))
        mid[i] = m
        upper[i] = m + mult * sd
        lower[i] = m - mult * sd
    return mid, upper, lower


def tf_price_change(candles):
    if not candles or len(candles) < 2:
        return None
    a = float(candles[-2].get("close") or 0)
    b = float(candles[-1].get("close") or 0)
    return float((b - a) / a * 100.0) if a > 0 else None


def _macd_bias(closes):
    if closes is None or len(closes) < 35:
        return "—"
    c = np.asarray(closes, dtype=float)
    macd = _ema_series(c, 12) - _ema_series(c, 26)
    return "bull" if macd[-1] > float(np.mean(macd[-9:])) else "bear"


def _ma_ema_cross(closes, lookback=3):
    if closes is None or len(closes) < 25:
        return "—"
    e9, e21 = _ema_series(closes, 9), _ema_series(closes, 21)
    if e9 is None or e21 is None:
        return "—"
    for i in range(-1, -lookback - 1, -1):
        if abs(i) >= len(e9) or abs(i - 1) >= len(e9):
            break
        prev, curr = e9[i - 1] - e21[i - 1], e9[i] - e21[i]
        if prev <= 0 and curr > 0:
            return "bull_cross"
        if prev >= 0 and curr < 0:
            return "bear_cross"
    return "bull" if e9[-1] > e21[-1] else ("bear" if e9[-1] < e21[-1] else "—")


def _pvt_bias(closes, volumes, lookback=6):
    if closes is None or volumes is None or len(closes) < lookback + 2:
        return "—"
    c, v = np.asarray(closes, dtype=float), np.asarray(volumes, dtype=float)
    pvt = np.zeros(len(c))
    for i in range(1, len(c)):
        prev = c[i - 1]
        pvt[i] = pvt[i - 1] + (v[i] * ((c[i] - prev) / prev) if prev > 0 else 0.0)
    slope = float(pvt[-1] - pvt[-lookback])
    avg_v = float(np.mean(v[-lookback:])) or 1.0
    norm = slope / avg_v
    return "rising" if norm > 0.15 else ("falling" if norm < -0.15 else "flat")


def _volume_on_cross(volumes, cross, avg_lookback=20):
    if cross not in ("bull_cross", "bear_cross") or not volumes or len(volumes) < avg_lookback + 2:
        return "—"
    ratio = float(volumes[-1]) / (float(np.mean(volumes[-(avg_lookback + 1) : -1])) or 1.0)
    return "strong" if ratio >= 1.5 else ("normal" if ratio >= 1.0 else "weak")


def _oi_bias(symbol, price_chg=None):
    oi_rows = fetch_oi_candles(symbol)
    if not oi_rows or len(oi_rows) < 5:
        return "—", "—"
    closes = [float(x.get("close") or x.get("oi") or 0) for x in oi_rows if (x.get("close") or x.get("oi"))]
    if len(closes) < 5:
        return "—", "—"
    norm = (closes[-1] - closes[0]) / (abs(sum(closes) / len(closes)) or 1.0)
    oi_dir = "rising" if norm > 0.008 else ("falling" if norm < -0.008 else "flat")
    if price_chg is None:
        return oi_dir, "—"
    if price_chg > 0.05 and oi_dir == "rising":
        return oi_dir, "strong_long"
    if price_chg < -0.05 and oi_dir == "rising":
        return oi_dir, "strong_short"
    if abs(price_chg) > 0.05 and oi_dir == "falling":
        return oi_dir, "weak"
    return oi_dir, "mixed"


def _trend_bias(closes):
    if closes is None or len(closes) < 20:
        return "—"
    c = np.asarray(closes, dtype=float)
    px, s20 = float(c[-1]), float(np.mean(c[-20:]))
    s50 = float(np.mean(c[-50:])) if len(c) >= 50 else float(np.mean(c))
    return "bullish" if px > s20 > s50 else ("bearish" if px < s20 < s50 else "mixed")


def _atr(candles, period=14):
    if not candles or len(candles) < period + 1:
        return None
    trs = [
        max(
            float(candles[i]["high"]) - float(candles[i]["low"]),
            abs(float(candles[i]["high"]) - float(candles[i - 1]["close"])),
            abs(float(candles[i]["low"]) - float(candles[i - 1]["close"])),
        )
        for i in range(1, len(candles))
    ]
    return float(sum(trs[-period:]) / period) if len(trs) >= period else None


def _tech_score_parts(chg, rsi, trend, macd, cross="—", pvt="—", vol_conf="—", oi_conf="—", adx_val=None):
    score = 0
    if chg is not None:
        score += 1 if chg > 0.15 else (-1 if chg < -0.15 else 0)
    if rsi is not None:
        score += 1 if rsi < 35 else (-1 if rsi > 65 else 0)
    score += 1 if trend == "bullish" else (-1 if trend == "bearish" else 0)
    score += 1 if macd == "bull" else (-1 if macd == "bear" else 0)
    score += {"bull_cross": 2, "bear_cross": -2, "bull": 1, "bear": -1}.get(cross, 0)
    score += 1 if pvt == "rising" else (-1 if pvt == "falling" else 0)
    if cross in ("bull_cross", "bear_cross"):
        if vol_conf == "strong":
            score += 1 if "bull" in cross else -1
        elif vol_conf == "weak":
            score -= 1 if "bull" in cross else 1
    score += {"strong_long": 2, "strong_short": -2, "weak": -1}.get(oi_conf, 0)
    if adx_val is not None:
        if adx_val > 25:
            score += 1 if score > 0 else (-1 if score < 0 else 0)
        elif adx_val < 18:
            score = int(score * 0.4)
    return score


def _tech_decision(score, tf=None, adx_val=None):
    tl, ts = (5, -4) if (adx_val is not None and adx_val < 18) else (3, -2)
    if score <= ts:
        return "SHORT"
    if score >= tl:
        return "LONG"
    if score >= 2 and tf == "4h" and (adx_val is None or adx_val >= 18):
        return "LONG"
    return "HOLD"


def _confidence_pct(score, cross="—", vol_conf="—", oi_conf="—", side="HOLD", tf=None, adx_val=None):
    base = int(24 + abs(int(score)) * 11.0)
    if cross in ("bull_cross", "bear_cross"):
        base += 5 + (5 if vol_conf == "strong" else (-3 if vol_conf == "weak" else 0))
    if oi_conf in ("strong_long", "strong_short"):
        base += 7
    elif oi_conf == "weak":
        base -= 4
    if side == "SHORT":
        base += 10 + (8 if tf == "4h" else (4 if tf == "1h" else -2))
    elif side == "LONG":
        base -= 6 - (5 if tf == "4h" else (-8 if tf == "15m" else -2))
    if adx_val is not None and adx_val > 25:
        base += 4
    return max(12, min(96, base))


def _ema_mtf_label(symbol):
    dirs = []
    for tf in EMA_MTF_TFS:
        c = fetch_candles(symbol, tf["resolution"], tf["days"])
        b = _ma_ema_cross([float(x["close"]) for x in c]) if c and len(c) >= 25 else "—"
        dirs.append("bull" if b in ("bull_cross", "bull") else ("bear" if b in ("bear_cross", "bear") else "flat"))
    bn, sn, tot = dirs.count("bull"), dirs.count("bear"), len(dirs)
    if bn >= 3:
        return f"BULL {bn}/{tot}"
    if sn >= 3:
        return f"BEAR {sn}/{tot}"
    return "FLAT" if bn == 0 and sn == 0 else f"MIXED {bn}B/{sn}S"


def _partner_side(partner, tf_key):
    if not partner:
        return "HOLD"
    cfg = CONF_TFS[tf_key]
    c = fetch_candles(partner, cfg["resolution"], cfg["days"])
    if not c or len(c) < 20:
        return "HOLD"
    closes = [float(x["close"]) for x in c]
    vols = [float(x.get("volume") or 0) for x in c]
    chg = tf_price_change(c)
    rsi = rsi_series(closes)[-1]
    cross = _ma_ema_cross(closes)
    _, oi_c = _oi_bias(partner, chg)
    raw = _tech_score_parts(chg, rsi, _trend_bias(closes), _macd_bias(closes), cross, _pvt_bias(closes, vols), _volume_on_cross(vols, cross), oi_c)
    return _tech_decision(raw, tf=cfg["label"])


def build_tf_row(symbol, tf_key):
    cfg = CONF_TFS[tf_key]
    candles = fetch_candles(symbol, cfg["resolution"], cfg["days"])
    closes = [float(x["close"]) for x in candles] if candles else []
    vols = [float(x.get("volume") or 0) for x in candles] if candles else []
    highs = [float(x["high"]) for x in candles] if candles else []
    lows = [float(x["low"]) for x in candles] if candles else []
    chg = tf_price_change(candles)
    rsi = rsi_series(closes)[-1] if closes else None
    cross = _ma_ema_cross(closes)
    vol_c = _volume_on_cross(vols, cross)
    _, oi_c = _oi_bias(symbol, chg)
    adx_val = None
    if compute_adx and len(closes) > 20:
        try:
            adx_val = float(compute_adx(np.array(highs), np.array(lows), np.array(closes)))
        except Exception:
            adx_val = None
    raw = _tech_score_parts(chg, rsi, _trend_bias(closes), _macd_bias(closes), cross, _pvt_bias(closes, vols), vol_c, oi_c, adx_val=adx_val)
    tech = _tech_decision(raw, tf=cfg["label"], adx_val=adx_val)
    conf = _confidence_pct(raw, cross, vol_c, oi_c, side=tech, tf=cfg["label"], adx_val=adx_val)
    px = closes[-1] if closes else None
    atr_v = _atr(candles)
    tgt, mv = "—", "—"
    if px and atr_v and tech in ("LONG", "SHORT"):
        t = px + atr_v * 1.8 if tech == "LONG" else px - atr_v * 1.8
        tgt = round(t, 2 if px > 10 else 4)
        mv = f"{(t - px) / px * 100:+.1f}%"
    partner = PAIR_MAP.get(symbol)
    p_side = _partner_side(partner, tf_key)
    pair_col = "—" if not partner else ("NEUTRAL" if tech == "HOLD" or p_side == "HOLD" else ("ALIGN" if tech == p_side else "CONFLICT"))
    adx_disp = f"{adx_val:.1f} ({'strong' if adx_val > 25 else ('mod' if adx_val > 18 else 'weak')})" if adx_val is not None else "—"
    icon = {"LONG": "🟢 LONG", "SHORT": "🔴 SHORT", "HOLD": "⚪ HOLD"}.get(tech, tech)
    return {
        "TF": cfg["label"],
        "Chg%": round(chg, 2) if chg is not None else "—",
        "RSI": round(rsi, 1) if rsi is not None else "—",
        "EMA Cross": cross.replace("_", " "),
        "EMA_MTF": _ema_mtf_label(symbol),
        "PVT": _pvt_bias(closes, vols),
        "Vol@Cross": vol_c,
        "OI+Price": oi_c.replace("_", " "),
        "ADX": adx_disp,
        "Tech": icon,
        "PairAlign": pair_col,
        "Conf%": conf,
        "Target": tgt,
        "Move": mv,
    }


# ---------------------------------------------------------------------------
# UI Layout
# ---------------------------------------------------------------------------
if "symbol" not in st.session_state:
    st.session_state.symbol = "BTCUSD"

st.markdown("### Leverage Signal")
st.caption(f"{now_ist().strftime('%Y-%m-%d %H:%M:%S')} IST · HYBRID + PairAlign + EMA_MTF + ADX + Bollinger + RSI + Funding/OI")

cols = st.columns(len(ASSETS))
for col, sym in zip(cols, ASSETS):
    with col:
        if st.button(LABELS.get(sym, sym), key=f"a_{sym}", type="primary" if st.session_state.symbol == sym else "secondary", use_container_width=True):
            st.session_state.symbol = sym
            st.rerun()

symbol = st.session_state.symbol
ticker = fetch_ticker(symbol)
price = float(ticker.get("mark_price") or ticker.get("close") or 0)
chg_24h = float(ticker.get("ltp_change_24h") or 0)
funding_pct = float(ticker.get("funding_rate")) if ticker.get("funding_rate") is not None else None
regime = funding_regime(funding_pct) if (funding_regime and funding_pct is not None) else "UNKNOWN"
oi_usd = float(ticker.get("oi_value_usd") or 0)

m1, m2, m3, m4 = st.columns(4)
m1.metric(f"{LABELS.get(symbol, symbol)} Mark Price", f"${price:,.2f}" if price else "—", f"{chg_24h:+.2f}% (24h)")
m2.metric("Funding (8h)", f"{funding_pct:.5f}%" if funding_pct is not None else "—", regime.replace("_", " "))
m3.metric("Open Interest", f"${oi_usd/1e6:,.2f}M" if oi_usd else "—", REGIME_BIAS.get(regime, "")[:28])
m4.metric("24h Turnover", f"${float(ticker.get('turnover_usd') or 0)/1e6:,.2f}M")

st.markdown("#### Multi-TF Confluence (HYBRID + PairAlign + EMA_MTF + ADX)")
rows = [build_tf_row(symbol, tf) for tf in ["15m", "1h", "4h"]]
st.dataframe(rows, use_container_width=True, hide_index=True)

longs = sum(1 for r in rows if "LONG" in str(r.get("Tech", "")))
shorts = sum(1 for r in rows if "SHORT" in str(r.get("Tech", "")))
holds = len(rows) - longs - shorts
bias_4h = next(("LONG" if "LONG" in str(r["Tech"]) else ("SHORT" if "SHORT" in str(r["Tech"]) else "HOLD") for r in rows if r["TF"] == "4h"), "HOLD")
aligned = sum(1 for r in rows if bias_4h != "HOLD" and bias_4h in str(r["Tech"]))
st.caption(f"MTF Summary: {longs} LONG · {shorts} SHORT · {holds} HOLD · {f'{aligned}/3 ALIGN {bias_4h}' if bias_4h != 'HOLD' else 'NO BIAS'} (4h bias)")

if tg_configured():
    strong = [r for r in rows if (r.get("Conf%") or 0) >= 60 and ("LONG" in str(r["Tech"]) or "SHORT" in str(r["Tech"]))]
    if strong:
        key = "|".join(f"{r['TF']}:{r['Tech']}:{r['Conf%']}" for r in strong)
        if st.session_state.get("last_tg_alert") != key:
            lines = [f"<b>{LABELS.get(symbol, symbol)}</b> Strong Signal"] + [
                f"{r['TF']}: {r['Tech']} | Conf {r['Conf%']}% | Target {r['Target']} ({r['Move']})" for r in strong
            ]
            if send_message("\n".join(lines)):
                st.session_state.last_tg_alert = key
                st.success("Telegram alert sent")

# Interactive Chart with TF selector, Bollinger Bands, Colored Volume, RSI Subplot
if HAS_PLOTLY:
    c_tf, c_bb, c_ema, c_sr = st.columns([2, 1, 1, 1])
    with c_tf:
        chart_tf = st.selectbox("Chart Timeframe", list(CHART_TFS.keys()), index=2, label_visibility="collapsed")
    with c_bb:
        show_bb = st.checkbox("Bollinger Bands", value=True)
    with c_ema:
        show_ema = st.checkbox("EMA 9/21", value=True)
    with c_sr:
        show_sr = st.checkbox("S/R Levels", value=True)

    candles = fetch_candles(symbol, chart_tf, CHART_TFS[chart_tf])
    if candles and len(candles) > 30:
        times = [datetime.fromtimestamp(int(x.get("time") or x.get("timestamp") or 0), tz=timezone.utc) for x in candles]
        opens = [float(x["open"]) for x in candles]
        highs = [float(x["high"]) for x in candles]
        lows = [float(x["low"]) for x in candles]
        closes_arr = np.array([float(x["close"]) for x in candles], dtype=float)
        vols = [float(x.get("volume") or 0) for x in candles]
        vol_colors = ["rgba(16,185,129,0.55)" if closes_arr[i] >= opens[i] else "rgba(239,68,68,0.55)" for i in range(len(closes_arr))]
        rsi_vals = rsi_series(closes_arr, 14)

        fig = make_subplots(
            rows=3,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.035,
            row_heights=[0.60, 0.20, 0.20],
        )
        fig.add_trace(go.Candlestick(x=times, open=opens, high=highs, low=lows, close=closes_arr, name="Price"), row=1, col=1)

        if show_bb:
            bb_m, bb_u, bb_l = bollinger_bands(closes_arr, 20, 2.0)
            fig.add_trace(go.Scatter(x=times, y=bb_u, mode="lines", name="BB Upper", line=dict(color="rgba(56,189,248,0.45)", width=1)), row=1, col=1)
            fig.add_trace(go.Scatter(x=times, y=bb_l, mode="lines", name="BB Lower", fill="tonexty", fillcolor="rgba(56,189,248,0.06)", line=dict(color="rgba(56,189,248,0.45)", width=1)), row=1, col=1)
            fig.add_trace(go.Scatter(x=times, y=bb_m, mode="lines", name="BB Mid", line=dict(color="rgba(148,163,184,0.35)", width=1, dash="dot")), row=1, col=1)

        if show_ema and len(closes_arr) >= 21:
            fig.add_trace(go.Scatter(x=times, y=_ema_series(closes_arr, 9), mode="lines", name="EMA9", line=dict(color="#f59e0b", width=1.4)), row=1, col=1)
            fig.add_trace(go.Scatter(x=times, y=_ema_series(closes_arr, 21), mode="lines", name="EMA21", line=dict(color="#38bdf8", width=1.4)), row=1, col=1)

        if show_sr and structure_levels and len(closes_arr) >= 40:
            lv = structure_levels(np.array(highs), np.array(lows), closes_arr)
            fig.add_hline(y=lv["resistance"], line_dash="dash", line_color="rgba(239,68,68,0.7)", annotation_text=f"RES {lv['resistance']:,.2f}", row=1, col=1)
            fig.add_hline(y=lv["support"], line_dash="dash", line_color="rgba(16,185,129,0.7)", annotation_text=f"SUP {lv['support']:,.2f}", row=1, col=1)

        fig.add_trace(go.Bar(x=times, y=vols, name="Volume", marker_color=vol_colors), row=2, col=1)
        fig.add_trace(go.Scatter(x=times, y=rsi_vals, mode="lines", name="RSI(14)", line=dict(color="#38bdf8", width=1.35)), row=3, col=1)
        fig.add_hline(y=70, line_dash="dot", line_color="rgba(239,68,68,0.5)", row=3, col=1)
        fig.add_hline(y=30, line_dash="dot", line_color="rgba(16,185,129,0.5)", row=3, col=1)

        f_str = f"Funding {funding_pct:.4f}% ({regime})" if funding_pct is not None else ""
        fig.update_layout(
            height=640,
            margin=dict(l=10, r=10, t=42, b=10),
            xaxis_rangeslider_visible=False,
            template="plotly_dark",
            title=f"{LABELS.get(symbol, symbol)} {chart_tf} · EMA9/21 + Bollinger + Volume + RSI · {f_str}",
        )
        fig.update_yaxes(title_text="Price", row=1, col=1)
        fig.update_yaxes(title_text="Volume", row=2, col=1)
        fig.update_yaxes(title_text="RSI", range=[0, 100], row=3, col=1)
        st.plotly_chart(fig, use_container_width=True)

        if squeeze_handoff:
            sq = squeeze_handoff(np.array(highs), np.array(lows), closes_arr)
            st.info(f"Squeeze Check ({chart_tf}): **{sq.get('reason')}** · ATR ratio: {sq.get('atr_ratio')} · ADX: {sq.get('adx')}")

st.markdown("#### Paper Trading History")
paper = load_paper_state()
open_trades = paper.get("open_trades", [])
history = paper.get("history", [])
if open_trades:
    st.write("**Open Trades**")
    clean = []
    for t in open_trades:
        if not isinstance(t, dict):
            continue
        sym_t = t.get("symbol", "")
        entry = float(t.get("entry") or 0)
        live = float(fetch_ticker(sym_t).get("mark_price") or entry) if sym_t else entry
        side = str(t.get("side") or "").upper()
        upnl = ((live - entry) / entry * 100.0) if (side == "LONG" and entry > 0) else (((entry - live) / entry * 100.0) if (side == "SHORT" and entry > 0) else 0.0)
        clean.append({"Symbol": sym_t, "TF": t.get("tf"), "Side": side, "Entry": entry, "Live": round(live, 2), "uPnL%": round(upnl, 2), "SL": t.get("stop_loss"), "TP": t.get("take_profit")})
    if clean:
        st.dataframe(clean, use_container_width=True, hide_index=True)
else:
    st.caption("No open paper trades")

if history:
    st.write("**Recent History** (last 10)")
    clean_h = [{"Symbol": t.get("symbol"), "Side": t.get("side"), "Entry": t.get("entry"), "Exit": t.get("exit") or t.get("exit_price"), "PnL%": t.get("pnl") or t.get("pnl_pct")} for t in history[-10:] if isinstance(t, dict)]
    if clean_h:
        st.dataframe(clean_h, use_container_width=True, hide_index=True)

if st.button("Refresh", use_container_width=True):
    st.cache_data.clear()
    st.rerun()
