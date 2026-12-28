(() => {
  "use strict";

  const state = {
    symbol: "BTCUSD",
    tf: "1h",
    tab: "overview",
    currency: "INR",
    overview: null,
    analysis: null,
    chartData: null,
    paper: null,
    // Chart viewport (slice indices into candles array)
    viewStart: 0,
    viewEnd: 0,
    hoverIdx: -1,
    dragging: false,
    dragStartX: 0,
    dragStartView: [0, 0],
    overlays: { ema: true, bb: true, sr: true, fc: true, vol: true, rsi: true },
  };

  // ---------- Helpers ----------
  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function fmtPrice(v, sym = state.symbol) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    const n = Number(v);
    const digits = n < 10 ? 4 : n < 200 ? 3 : 2;
    return n.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  }

  function fmtCompact(v) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    const n = Number(v);
    if (Math.abs(n) >= 1e9) return `$${(n / 1e9).toFixed(2)}B`;
    if (Math.abs(n) >= 1e6) return `$${(n / 1e6).toFixed(2)}M`;
    if (Math.abs(n) >= 1e3) return `$${(n / 1e3).toFixed(1)}K`;
    return `$${n.toFixed(0)}`;
  }

  function fmtSignedPct(v, digits = 2) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    const n = Number(v);
    return `${n >= 0 ? "+" : ""}${n.toFixed(digits)}%`;
  }

  function fmtTimeShort(tsSec, tf) {
    const d = new Date(tsSec * 1000);
    // Display in IST
    const ist = new Date(d.getTime() + 5.5 * 3600 * 1000);
    const mm = String(ist.getUTCMonth() + 1).padStart(2, "0");
    const dd = String(ist.getUTCDate()).padStart(2, "0");
    const hh = String(ist.getUTCHours()).padStart(2, "0");
    const mi = String(ist.getUTCMinutes()).padStart(2, "0");
    return tf === "1d" ? `${mm}/${dd}` : `${mm}/${dd} ${hh}:${mi}`;
  }

  function tagClass(side) {
    const s = String(side || "").toUpperCase();
    if (s.includes("LONG") || s.includes("BULL") || s === "ALIGN") return "long";
    if (s.includes("SHORT") || s.includes("BEAR") || s === "CONFLICT") return "short";
    if (s.includes("EXTREME")) return "warn";
    return "neutral";
  }

  function regimeTagClass(reg) {
    if (!reg) return "neutral";
    if (reg === "EXTREME_POSITIVE" || reg === "EXTREME_NEGATIVE") return "warn";
    if (reg === "MILD_POSITIVE") return "long";
    if (reg === "MILD_NEGATIVE") return "short";
    return "neutral";
  }

  function escapeHtml(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  async function apiGet(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
    return r.json();
  }

  async function apiPost(url, body) {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
    return r.json();
  }

  function updateClock() {
    const now = new Date();
    const ist = new Date(now.getTime() + 5.5 * 3600 * 1000);
    const hh = String(ist.getUTCHours()).padStart(2, "0");
    const mm = String(ist.getUTCMinutes()).padStart(2, "0");
    const ss = String(ist.getUTCSeconds()).padStart(2, "0");
    $("#clock-meta").textContent = `${hh}:${mm}:${ss} IST`;
  }

  // ---------- Rendering: Asset Strip ----------
  function renderOverview() {
    const data = state.overview;
    if (!data) return;
    $("#session-meta").textContent = `${data.session || "—"} Session`;
    $("#dvol-meta").textContent = data.dvol ? `DVOL ${data.dvol} (${data.vol_bucket})` : "DVOL —";
    $("#footer-status").textContent = `Updated ${data.updated_ist} · Delta Exchange India`;

    const strip = $("#asset-strip");
    strip.innerHTML = data.assets
      .map((a) => {
        const chg = Number(a.change_24h_pct || 0);
        const chgCls = chg >= 0 ? "long-text" : "short-text";
        const active = a.symbol === state.symbol ? "active" : "";
        const sqFlag = a.handoff ? "⚡ BREAK" : a.squeeze ? "SQUEEZE" : "";
        return `
          <button class="asset-card ${active}" data-sym="${a.symbol}" type="button">
            <div class="asset-card-top">
              <span class="asset-card-sym">${a.label}USD</span>
              <span class="signal-tag ${tagClass(a.side_1h)}">${a.side_1h} ${a.confidence_1h || 0}%</span>
            </div>
            <div class="asset-card-price">${fmtPrice(a.mark_price, a.symbol)}</div>
            <div class="asset-card-meta">
              <span class="mono ${chgCls}">${fmtSignedPct(chg)}</span>
              <span class="mono">F: ${a.funding_rate_pct != null ? a.funding_rate_pct.toFixed(4) + "%" : "—"}</span>
              ${sqFlag ? `<span class="amber-text">${sqFlag}</span>` : `<span>RSI ${a.rsi_1h ?? "—"}</span>`}
            </div>
          </button>`;
      })
      .join("");

    $$("#asset-strip .asset-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const sym = btn.dataset.sym;
        if (sym && sym !== state.symbol) {
          state.symbol = sym;
          renderOverview();
          loadSymbolData(true);
        }
      });
    });

    renderSqueezePanel();
  }

  // ---------- Rendering: Analysis ----------
  function renderAnalysis() {
    const a = state.analysis;
    if (!a) return;
    const t = a.ticker;
    const s = a.summary;

    $("#hero-symbol").textContent = t.symbol;
    $("#hero-name").textContent = t.name;
    const biasTag = $("#hero-4h-bias");
    biasTag.className = `signal-tag ${tagClass(s.bias_4h)}`;
    biasTag.textContent = `4H ${s.bias_4h}`;

    $("#hero-price").textContent = fmtPrice(t.mark_price, t.symbol);
    const chgEl = $("#hero-chg");
    chgEl.textContent = `${fmtSignedPct(t.change_24h_pct)} (24h)`;
    chgEl.className = `hero-chg mono ${(t.change_24h_pct || 0) >= 0 ? "long-text" : "short-text"}`;

    $("#stat-basis").textContent = `${fmtPrice(t.spot_price, t.symbol)} · ${fmtSignedPct(t.basis_pct, 3)}`;
    const fEl = $("#stat-funding");
    fEl.textContent = t.funding_rate_pct != null ? `${t.funding_rate_pct.toFixed(5)}%` : "—";
    fEl.className = `stat-val mono ${t.funding_rate_pct > 0.03 ? "amber-text" : t.funding_rate_pct < -0.02 ? "short-text" : ""}`;
    $("#stat-funding-regime").textContent = (t.funding_regime || "UNKNOWN").replace(/_/g, " ");

    $("#stat-oi").textContent = fmtCompact(t.oi_usd);
    const oiChg = $("#stat-oi-chg");
    oiChg.textContent = t.oi_chg_6h_pct != null ? `6h: ${fmtSignedPct(t.oi_chg_6h_pct)}` : "6h: —";
    oiChg.className = `stat-sub mono ${t.oi_chg_6h_pct > 0 ? "long-text" : t.oi_chg_6h_pct < 0 ? "short-text" : ""}`;

    $("#stat-turnover").textContent = fmtCompact(t.turnover_usd);
    $("#stat-range").textContent = `${fmtPrice(t.low_24h, t.symbol)} – ${fmtPrice(t.high_24h, t.symbol)}`;

    $("#stat-mtf-align").textContent = s.align_text;
    $("#stat-ema-mtf").textContent = `EMA MTF: ${a.ema_mtf?.label || "—"}`;
    $("#mtf-tally").textContent = `${s.longs} LONG · ${s.shorts} SHORT · ${s.holds} HOLD`;

    // Confluence Matrix table
    const tbody = $("#confluence-tbody");
    tbody.innerHTML = a.rows
      .map((r) => {
        const sideCls = tagClass(r.side);
        const barColor = sideCls === "long" ? "var(--long)" : sideCls === "short" ? "var(--short)" : "var(--text-dim)";
        const adxTxt = r.adx != null ? `${r.adx} (${r.adx_strength})` : "—";
        const diTxt = r.plus_di != null ? ` +${r.plus_di}/−${r.minus_di}` : "";
        const tgt = r.target != null ? `${fmtPrice(r.target, t.symbol)} (${fmtSignedPct(r.move_pct, 1)})` : "—";
        return `
          <tr>
            <td class="mono"><strong>${r.tf}</strong></td>
            <td><span class="signal-tag ${sideCls}">${r.side}</span></td>
            <td>
              <div class="conf-bar-wrap mono">
                <div class="conf-bar"><span style="width:${r.confidence || 0}%;background:${barColor}"></span></div>
                <span>${r.confidence || 0}%</span>
              </div>
            </td>
            <td class="mono ${r.score > 0 ? "long-text" : r.score < 0 ? "short-text" : ""}">${r.score > 0 ? "+" : ""}${r.score ?? 0}</td>
            <td class="mono ${(r.chg_pct || 0) >= 0 ? "long-text" : "short-text"}">${fmtSignedPct(r.chg_pct)}</td>
            <td class="mono ${r.rsi > 70 ? "short-text" : r.rsi < 30 ? "long-text" : ""}">${r.rsi ?? "—"}</td>
            <td class="mono">${escapeHtml((r.ema_cross || "—").replace(/_/g, " "))}</td>
            <td class="mono muted-sm">${escapeHtml(r.ema_mtf || "—")}</td>
            <td>${escapeHtml(r.pvt || "—")}</td>
            <td>${escapeHtml(r.vol_conf || "—")}</td>
            <td>${escapeHtml((r.oi_conf || "—").replace(/_/g, " "))}</td>
            <td class="mono">${adxTxt}<span class="muted-sm">${diTxt}</span></td>
            <td><span class="signal-tag ${tagClass(r.pair_align)}">${r.pair_align || "—"}</span></td>
            <td class="mono">${tgt}</td>
          </tr>`;
      })
      .join("");

    renderStructurePanel();
    renderSqueezePanel();
    seedConfluenceFromAnalysis();
  }

  function renderStructurePanel() {
    const a = state.analysis;
    const panel = $("#structure-panel");
    if (!a || !a.structure) {
      panel.innerHTML = `<div class="empty-cell">Insufficient structure bars for ${state.symbol}.</div>`;
      return;
    }
    const st = a.structure;
    const px = a.ticker.mark_price;
    $("#structure-pos-label").textContent = `Range pos: ${st.range_pos_pct}%`;

    const planCard = (side, plan) => {
      const cls = side === "LONG" ? "long" : "short";
      if (!plan) {
        let stateLbl = "Mid-range";
        let stateDesc = `Price is between structure edges. No clean ${side.toLowerCase()} trigger yet.`;
        if (px < st.support) {
          stateLbl = "Below support";
          stateDesc = `Price is ${(((st.support - px) / st.support) * 100).toFixed(2)}% below 1h support (${fmtPrice(st.support)}). Wait for reclaim or retest.`;
        } else if (px > st.resistance) {
          stateLbl = "Above resistance";
          stateDesc = `Price is ${(((px - st.resistance) / st.resistance) * 100).toFixed(2)}% above 1h resistance (${fmtPrice(st.resistance)}). Wait for pullback or retest.`;
        }
        return `
          <div class="plan-box">
            <div class="plan-box-head">
              <span class="signal-tag ${cls}">${side}</span>
              <span class="muted-sm">${stateLbl}</span>
            </div>
            <div class="muted-sm" style="margin-top:8px;">${stateDesc}</div>
          </div>`;
      }
      return `
        <div class="plan-box">
          <div class="plan-box-head">
            <span class="signal-tag ${cls}">${side} · ${escapeHtml(plan.style)}</span>
            <button class="btn-subtle btn-send-plan" data-side="${side}" type="button">Size</button>
          </div>
          <div class="plan-kv"><span>Entry</span><strong>${fmtPrice(plan.entry)}</strong></div>
          <div class="plan-kv"><span>Stop</span><strong class="short-text">${fmtPrice(plan.stop)}</strong></div>
          <div class="plan-kv"><span>Target</span><strong class="long-text">${fmtPrice(plan.target)}</strong></div>
        </div>`;
    };

    panel.innerHTML = `
      <div class="range-gauge">
        <div class="range-labels mono">
          <span class="long-text">SUP ${fmtPrice(st.support)}</span>
          <span>LIVE ${fmtPrice(px)}</span>
          <span class="short-text">RES ${fmtPrice(st.resistance)}</span>
        </div>
        <div class="range-track">
          <div class="range-marker" style="left:${st.range_pos_pct}%"></div>
        </div>
      </div>
      <div class="pivots-row mono">
        <div class="pivot-cell"><span class="muted-sm">S1</span><span class="long-text">${fmtPrice(st.pivots.s1)}</span></div>
        <div class="pivot-cell"><span class="muted-sm">Pivot</span><span>${fmtPrice(st.pivots.pivot)}</span></div>
        <div class="pivot-cell"><span class="muted-sm">R1</span><span class="short-text">${fmtPrice(st.pivots.r1)}</span></div>
      </div>
      <div class="plan-grid">
        ${planCard("LONG", a.entry_plans?.LONG)}
        ${planCard("SHORT", a.entry_plans?.SHORT)}
      </div>`;

    $$(".btn-send-plan").forEach((btn) => {
      btn.addEventListener("click", () => {
        const side = btn.dataset.side;
        const plan = a.entry_plans?.[side];
        if (plan) {
          $("#sz-entry").value = plan.entry;
          $("#sz-stop").value = plan.stop;
          $("#sz-target").value = plan.target;
          switchTab("sizer");
          calcPositionSize();
        }
      });
    });
  }

  function renderSqueezePanel() {
    const panel = $("#squeeze-panel");
    const ov = state.overview;
    if (!ov) return;

    const rowsHtml = ov.assets
      .map((a) => {
        let badge = `<span class="signal-tag neutral">Normal</span>`;
        if (a.handoff) badge = `<span class="signal-tag ${tagClass(a.squeeze_direction)}">BREAK ${a.squeeze_direction}</span>`;
        else if (a.squeeze) badge = `<span class="signal-tag warn">SQUEEZE</span>`;
        return `
          <div class="squeeze-row">
            <strong class="mono">${a.label}</strong>
            <span class="muted-sm">${escapeHtml(a.squeeze_reason || "—")}</span>
            ${badge}
            <span class="mono muted-sm">ATR×${a.atr_ratio ?? "—"}</span>
            <span class="mono muted-sm">ADX ${a.adx_1h ?? "—"}</span>
          </div>`;
      })
      .join("");

    let fcHtml = "";
    const an = state.analysis;
    if (an && an.rows) {
      fcHtml = `<div class="forecast-strip">
        ${an.rows
          .map((r) => {
            const fc = r.forecast;
            if (!fc) return `<div class="fc-item"><span class="stat-label">${r.tf} Forecast</span><span class="mono muted-sm">—</span></div>`;
            return `
              <div class="fc-item">
                <span class="stat-label">${r.tf} Ensemble Fcst</span>
                <span class="mono"><strong>${fmtPrice(fc.point)}</strong></span>
                <span class="mono ${(fc.chg_pct || 0) >= 0 ? "long-text" : "short-text"}" style="font-size:11px;">${fmtSignedPct(fc.chg_pct)} · ${fc.bias}</span>
              </div>`;
          })
          .join("")}
      </div>`;
    }

    panel.innerHTML = rowsHtml + fcHtml;
  }

  // ---------- Interactive Multi-Pane Canvas Chart ----------
  function resetChartView() {
    if (!state.chartData) return;
    const n = state.chartData.candles.length;
    const show = Math.min(n, 110);
    state.viewStart = Math.max(0, n - show);
    state.viewEnd = n;
    drawChart();
  }

  function setupCanvasDPI(canvas) {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.parentElement.getBoundingClientRect();
    canvas.width = Math.max(100, Math.floor(rect.width * dpr));
    canvas.height = Math.max(100, Math.floor(rect.height * dpr));
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w: rect.width, h: rect.height };
  }

  function drawChart() {
    const canvas = $("#main-chart");
    const data = state.chartData;
    if (!canvas || !data || !data.candles.length) return;

    const { ctx, w, h } = setupCanvasDPI(canvas);
    ctx.clearRect(0, 0, w, h);

    // Funding info badge in toolbar
    const fStr = data.funding_rate_pct != null ? `Funding ${data.funding_rate_pct.toFixed(4)}% · ${(data.funding_regime || "").replace(/_/g, " ")}` : "Funding —";
    $("#chart-funding-info").textContent = fStr;

    const candles = data.candles;
    const start = Math.max(0, Math.min(candles.length - 10, Math.floor(state.viewStart)));
    const end = Math.max(start + 10, Math.min(candles.length, Math.ceil(state.viewEnd)));
    const visibleCount = end - start;
    const showFc = state.overlays.fc && data.forecast && end === candles.length;
    const fcSteps = showFc ? data.forecast.mid.length : 0;
    const totalSlots = visibleCount + fcSteps;

    const padL = 12;
    const padR = 72;
    const padT = 16;
    const padB = 24;
    const plotW = w - padL - padR;

    const showVol = state.overlays.vol;
    const showRsi = state.overlays.rsi;
    const usableH = h - padT - padB;
    let priceH = usableH;
    let volH = 0;
    let rsiH = 0;
    const gap = 10;
    if (showVol && showRsi) {
      priceH = usableH * 0.60;
      volH = usableH * 0.17;
      rsiH = usableH - priceH - volH - gap * 2;
    } else if (showVol) {
      priceH = usableH * 0.76;
      volH = usableH - priceH - gap;
    } else if (showRsi) {
      priceH = usableH * 0.74;
      rsiH = usableH - priceH - gap;
    }

    const priceTop = padT;
    const volTop = priceTop + priceH + (showVol ? gap : 0);
    const rsiTop = showVol ? volTop + volH + gap : priceTop + priceH + gap;

    // Price scale
    let minP = Infinity;
    let maxP = -Infinity;
    let maxVol = 0;
    for (let i = start; i < end; i++) {
      const c = candles[i];
      if (c.l < minP) minP = c.l;
      if (c.h > maxP) maxP = c.h;
      if (c.v > maxVol) maxVol = c.v;
      if (state.overlays.bb && data.bb_upper[i] != null) {
        if (data.bb_upper[i] > maxP) maxP = data.bb_upper[i];
        if (data.bb_lower[i] < minP) minP = data.bb_lower[i];
      }
    }
    if (showFc) {
      for (let j = 0; j < fcSteps; j++) {
        if (data.forecast.upper[j] > maxP) maxP = data.forecast.upper[j];
        if (data.forecast.lower[j] < minP) minP = data.forecast.lower[j];
      }
    }
    if (state.overlays.sr && data.structure) {
      if (data.structure.support >= minP * 0.94 && data.structure.support < minP) minP = data.structure.support;
      if (data.structure.resistance <= maxP * 1.06 && data.structure.resistance > maxP) maxP = data.structure.resistance;
    }
    const pPad = (maxP - minP) * 0.06 || 1;
    minP -= pPad;
    maxP += pPad;

    const xOf = (slot) => padL + ((slot + 0.5) / totalSlots) * plotW;
    const yPrice = (p) => priceTop + ((maxP - p) / (maxP - minP)) * priceH;
    const stepX = plotW / totalSlots;
    const bodyW = Math.max(2, Math.min(14, stepX * 0.66));

    // Horizontal grid & price axis
    ctx.strokeStyle = "rgba(30, 39, 51, 0.85)";
    ctx.lineWidth = 1;
    ctx.font = "10.5px 'JetBrains Mono', monospace";
    ctx.fillStyle = "#6c798a";
    ctx.textAlign = "left";
    const gridN = 5;
    for (let g = 0; g <= gridN; g++) {
      const p = minP + ((maxP - minP) * g) / gridN;
      const y = Math.round(yPrice(p)) + 0.5;
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(w - padR, y);
      ctx.stroke();
      ctx.fillText(fmtPrice(p), w - padR + 6, y + 3.5);
    }

    // Time axis labels
    ctx.textAlign = "center";
    const tStep = Math.max(1, Math.floor(visibleCount / 7));
    for (let i = start; i < end; i += tStep) {
      const x = xOf(i - start);
      ctx.fillText(fmtTimeShort(candles[i].t, data.tf), x, h - 7);
    }

    // Structure S/R levels
    if (state.overlays.sr && data.structure) {
      const drawLevel = (val, color, label) => {
        if (val < minP || val > maxP) return;
        const y = Math.round(yPrice(val)) + 0.5;
        ctx.save();
        ctx.setLineDash([5, 4]);
        ctx.strokeStyle = color;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(padL, y);
        ctx.lineTo(w - padR, y);
        ctx.stroke();
        ctx.setLineDash([]);
        const txt = `${label} ${fmtPrice(val)}`;
        const tw = ctx.measureText(txt).width;
        ctx.fillStyle = "rgba(10, 14, 20, 0.88)";
        ctx.fillRect(padL + 4, y - 15, tw + 8, 13);
        ctx.fillStyle = color;
        ctx.textAlign = "left";
        ctx.fillText(txt, padL + 8, y - 5);
        ctx.restore();
      };
      drawLevel(data.structure.resistance, "rgba(239, 68, 68, 0.85)", "RES");
      drawLevel(data.structure.support, "rgba(16, 185, 129, 0.85)", "SUP");
    }

    // Bollinger Bands channel
    if (state.overlays.bb) {
      ctx.save();
      ctx.beginPath();
      let started = false;
      for (let i = start; i < end; i++) {
        if (data.bb_upper[i] == null) continue;
        const x = xOf(i - start);
        const y = yPrice(data.bb_upper[i]);
        if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
      }
      for (let i = end - 1; i >= start; i--) {
        if (data.bb_lower[i] == null) continue;
        ctx.lineTo(xOf(i - start), yPrice(data.bb_lower[i]));
      }
      if (started) {
        ctx.closePath();
        ctx.fillStyle = "rgba(56, 189, 248, 0.07)";
        ctx.fill();
      }
      ctx.strokeStyle = "rgba(56, 189, 248, 0.40)";
      ctx.lineWidth = 1;
      for (const arr of [data.bb_upper, data.bb_lower]) {
        ctx.beginPath();
        let s = false;
        for (let i = start; i < end; i++) {
          if (arr[i] == null) continue;
          const x = xOf(i - start), y = yPrice(arr[i]);
          if (!s) { ctx.moveTo(x, y); s = true; } else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      ctx.setLineDash([3, 3]);
      ctx.strokeStyle = "rgba(138, 151, 168, 0.35)";
      ctx.beginPath();
      let sm = false;
      for (let i = start; i < end; i++) {
        if (data.bb_mid[i] == null) continue;
        const x = xOf(i - start), y = yPrice(data.bb_mid[i]);
        if (!sm) { ctx.moveTo(x, y); sm = true; } else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.restore();
    }

    // Forecast cone
    if (showFc && fcSteps > 0) {
      const lastIdx = visibleCount - 1;
      const lastClose = candles[end - 1].c;
      const lastX = xOf(lastIdx);
      const lastY = yPrice(lastClose);
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(lastX, lastY);
      for (let j = 0; j < fcSteps; j++) ctx.lineTo(xOf(visibleCount + j), yPrice(data.forecast.upper[j]));
      for (let j = fcSteps - 1; j >= 0; j--) ctx.lineTo(xOf(visibleCount + j), yPrice(data.forecast.lower[j]));
      ctx.closePath();
      ctx.fillStyle = data.forecast.bias === "LONG" ? "rgba(16, 185, 129, 0.12)" : data.forecast.bias === "SHORT" ? "rgba(239, 68, 68, 0.12)" : "rgba(245, 158, 11, 0.10)";
      ctx.fill();

      ctx.strokeStyle = data.forecast.bias === "LONG" ? "#10b981" : data.forecast.bias === "SHORT" ? "#ef4444" : "#f59e0b";
      ctx.lineWidth = 1.6;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.moveTo(lastX, lastY);
      for (let j = 0; j < fcSteps; j++) ctx.lineTo(xOf(visibleCount + j), yPrice(data.forecast.mid[j]));
      ctx.stroke();
      ctx.restore();
    }

    // Candlesticks
    for (let i = start; i < end; i++) {
      const c = candles[i];
      const x = xOf(i - start);
      const isUp = c.c >= c.o;
      const color = isUp ? "#10b981" : "#ef4444";
      ctx.strokeStyle = color;
      ctx.fillStyle = color;
      ctx.lineWidth = 1;

      const xWick = Math.round(x) + 0.5;
      ctx.beginPath();
      ctx.moveTo(xWick, yPrice(c.h));
      ctx.lineTo(xWick, yPrice(c.l));
      ctx.stroke();

      const yO = yPrice(c.o);
      const yC = yPrice(c.c);
      const yTop = Math.min(yO, yC);
      const bH = Math.max(1.5, Math.abs(yC - yO));
      ctx.fillRect(x - bodyW / 2, yTop, bodyW, bH);
    }

    // EMA 9 / EMA 21
    if (state.overlays.ema) {
      const drawLine = (arr, color) => {
        ctx.save();
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        for (let i = start; i < end; i++) {
          const x = xOf(i - start), y = yPrice(arr[i]);
          if (i === start) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
        ctx.restore();
      };
      drawLine(data.ema9, "#f59e0b");
      drawLine(data.ema21, "#38bdf8");
    }

    // Current price dashed line & pill
    const liveC = candles[candles.length - 1].c;
    const liveY = yPrice(liveC);
    if (liveY >= priceTop && liveY <= priceTop + priceH) {
      ctx.save();
      ctx.setLineDash([2, 2]);
      ctx.strokeStyle = "rgba(230, 236, 242, 0.35)";
      ctx.beginPath();
      ctx.moveTo(padL, liveY);
      ctx.lineTo(w - padR, liveY);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(w - padR + 2, liveY - 8, padR - 6, 16);
      ctx.fillStyle = "#e6ecf2";
      ctx.textAlign = "left";
      ctx.fillText(fmtPrice(liveC), w - padR + 6, liveY + 3.5);
      ctx.restore();
    }

    // Volume subplot
    if (showVol && maxVol > 0) {
      ctx.strokeStyle = "rgba(30, 39, 51, 0.85)";
      ctx.beginPath();
      ctx.moveTo(padL, volTop);
      ctx.lineTo(w - padR, volTop);
      ctx.stroke();
      ctx.fillStyle = "#5c6878";
      ctx.textAlign = "left";
      ctx.fillText("VOL", padL + 4, volTop + 11);

      for (let i = start; i < end; i++) {
        const c = candles[i];
        const x = xOf(i - start);
        const bh = (c.v / maxVol) * (volH - 4);
        ctx.fillStyle = c.c >= c.o ? "rgba(16, 185, 129, 0.48)" : "rgba(239, 68, 68, 0.48)";
        ctx.fillRect(x - bodyW / 2, volTop + volH - bh, bodyW, bh);
      }
    }

    // RSI subplot
    if (showRsi) {
      const yRsi = (r) => rsiTop + ((100 - r) / 100) * rsiH;
      ctx.save();
      ctx.fillStyle = "rgba(56, 189, 248, 0.04)";
      ctx.fillRect(padL, yRsi(70), plotW, yRsi(30) - yRsi(70));
      ctx.strokeStyle = "rgba(30, 39, 51, 0.9)";
      ctx.beginPath();
      ctx.moveTo(padL, rsiTop);
      ctx.lineTo(w - padR, rsiTop);
      ctx.stroke();

      for (const lv of [30, 50, 70]) {
        const y = Math.round(yRsi(lv)) + 0.5;
        ctx.setLineDash(lv === 50 ? [2, 3] : [4, 4]);
        ctx.strokeStyle = lv === 70 ? "rgba(239,68,68,0.45)" : lv === 30 ? "rgba(16,185,129,0.45)" : "rgba(138,151,168,0.22)";
        ctx.beginPath();
        ctx.moveTo(padL, y);
        ctx.lineTo(w - padR, y);
        ctx.stroke();
        ctx.fillStyle = "#6c798a";
        ctx.textAlign = "left";
        ctx.fillText(String(lv), w - padR + 6, y + 3.5);
      }
      ctx.setLineDash([]);
      ctx.fillStyle = "#5c6878";
      ctx.textAlign = "left";
      ctx.fillText("RSI 14", padL + 4, rsiTop + 11);

      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 1.35;
      ctx.beginPath();
      let started = false;
      for (let i = start; i < end; i++) {
        const rv = data.rsi[i];
        if (rv == null) continue;
        const x = xOf(i - start), y = yRsi(rv);
        if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.restore();
    }

    // Crosshair & readout
    const hi = state.hoverIdx;
    if (hi >= start && hi < end) {
      const cx = Math.round(xOf(hi - start)) + 0.5;
      ctx.save();
      ctx.strokeStyle = "rgba(148, 163, 184, 0.38)";
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(cx, padT);
      ctx.lineTo(cx, h - padB);
      ctx.stroke();
      ctx.restore();

      const c = candles[hi];
      const e9 = data.ema9[hi];
      const e21 = data.ema21[hi];
      const bbU = data.bb_upper[hi];
      const bbL = data.bb_lower[hi];
      const rsi = data.rsi[hi];
      const cls = c.c >= c.o ? "long-text" : "short-text";
      $("#chart-readout").innerHTML =
        `${fmtTimeShort(c.t, data.tf)} · O ${fmtPrice(c.o)} · H ${fmtPrice(c.h)} · L ${fmtPrice(c.l)} · <span class="${cls}">C ${fmtPrice(c.c)}</span> · V ${Number(c.v).toLocaleString("en-US", { maximumFractionDigits: 0 })} · <span class="amber-text">EMA9 ${fmtPrice(e9)}</span> · <span class="accent-text">EMA21 ${fmtPrice(e21)}</span>${bbU != null ? ` · BB ${fmtPrice(bbL)}–${fmtPrice(bbU)}` : ""}${rsi != null ? ` · RSI ${rsi.toFixed(1)}` : ""}`;
    } else {
      const last = candles[candles.length - 1];
      const rsiLast = data.rsi[candles.length - 1];
      $("#chart-readout").innerHTML =
        `${data.symbol} ${data.tf} (${data.count} bars) · Last C ${fmtPrice(last.c)} · <span class="amber-text">EMA9 ${fmtPrice(data.ema9[candles.length - 1])}</span> · <span class="accent-text">EMA21 ${fmtPrice(data.ema21[candles.length - 1])}</span>${rsiLast != null ? ` · RSI ${rsiLast.toFixed(1)}` : ""}${data.forecast ? ` · Fcst ${fmtSignedPct(data.forecast.chg_pct)} (${data.forecast.bias})` : ""}`;
    }
  }

  function bindChartEvents() {
    const canvas = $("#main-chart");
    canvas.addEventListener("mousemove", (e) => {
      const data = state.chartData;
      if (!data) return;
      const rect = canvas.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const padL = 12, padR = 72;
      const plotW = rect.width - padL - padR;

      if (state.dragging) {
        const dx = mx - state.dragStartX;
        const [s0, e0] = state.dragStartView;
        const count = e0 - s0;
        const shift = Math.round((-dx / plotW) * count);
        let ns = Math.max(0, Math.min(data.candles.length - count, s0 + shift));
        state.viewStart = ns;
        state.viewEnd = ns + count;
        drawChart();
        return;
      }

      const showFc = state.overlays.fc && data.forecast && Math.ceil(state.viewEnd) === data.candles.length;
      const totalSlots = (state.viewEnd - state.viewStart) + (showFc ? data.forecast.mid.length : 0);
      const frac = (mx - padL) / plotW;
      const idx = Math.floor(state.viewStart + frac * totalSlots);
      state.hoverIdx = idx >= state.viewStart && idx < state.viewEnd ? idx : -1;
      drawChart();
    });

    canvas.addEventListener("mouseleave", () => {
      state.hoverIdx = -1;
      state.dragging = false;
      drawChart();
    });

    canvas.addEventListener("mousedown", (e) => {
      state.dragging = true;
      state.dragStartX = e.clientX - canvas.getBoundingClientRect().left;
      state.dragStartView = [state.viewStart, state.viewEnd];
    });

    window.addEventListener("mouseup", () => { state.dragging = false; });

    canvas.addEventListener("wheel", (e) => {
      const data = state.chartData;
      if (!data) return;
      e.preventDefault();
      const n = data.candles.length;
      const count = state.viewEnd - state.viewStart;
      const factor = e.deltaY > 0 ? 1.15 : 0.87;
      const newCount = Math.max(20, Math.min(n, Math.round(count * factor)));
      state.viewEnd = Math.min(n, state.viewEnd);
      state.viewStart = Math.max(0, state.viewEnd - newCount);
      drawChart();
    }, { passive: false });

    canvas.addEventListener("dblclick", resetChartView);
    window.addEventListener("resize", () => {
      if (state.tab === "overview") drawChart();
      if (state.tab === "paper") drawEquityCurve();
    });
  }

  // ---------- Funding Confluence Tab ----------
  function seedConfluenceFromAnalysis() {
    const a = state.analysis;
    if (!a) return;
    const h1 = a.rows.find((r) => r.tf === "1h") || {};
    if (a.ticker.funding_rate_pct != null) $("#cf-funding").value = a.ticker.funding_rate_pct.toFixed(4);
    if (h1.rsi != null) $("#cf-rsi").value = h1.rsi;
    if (a.ticker.oi_chg_6h_pct != null) $("#cf-oi-chg").value = a.ticker.oi_chg_6h_pct;
    if (h1.chg_pct != null) $("#cf-px-chg").value = h1.chg_pct;
    renderConfluenceResult(a.confluence);
  }

  function renderConfluenceResult(res) {
    if (!res) return;
    const badge = $("#cf-regime-badge");
    badge.className = `signal-tag ${regimeTagClass(res.regime)}`;
    badge.textContent = (res.regime || "UNKNOWN").replace(/_/g, " ");
    $("#cf-regime-desc").textContent = res.regime_bias || "";

    const vLbl = $("#cf-verdict-label");
    vLbl.textContent = res.verdict;
    vLbl.className = `verdict-label ${res.side === "LONG" ? "long-text" : res.side === "SHORT" ? "short-text" : ""}`;
    $("#cf-verdict-action").textContent = res.action;
    $("#cf-long-score").textContent = `${res.long_score}/6`;
    $("#cf-short-score").textContent = `${res.short_score}/6`;

    const renderList = (el, items) => {
      el.innerHTML = (items || [])
        .map((txt) => {
          const isFail = txt.startsWith("FAIL") || txt.startsWith("SKIP");
          return `<li class="${isFail ? "fail" : "pass"}">${isFail ? "○" : "✓"} ${escapeHtml(txt)}</li>`;
        })
        .join("");
    };
    renderList($("#cf-long-list"), res.long_hits);
    renderList($("#cf-short-list"), res.short_hits);
  }

  async function evaluateConfluence() {
    const numOrNull = (id) => {
      const v = $(id).value.trim();
      return v === "" ? null : Number(v);
    };
    try {
      const res = await apiPost("/api/confluence", {
        funding_pct: numOrNull("#cf-funding"),
        rsi: numOrNull("#cf-rsi"),
        long_share_pct: numOrNull("#cf-long-share"),
        oi_chg_pct: numOrNull("#cf-oi-chg"),
        price_chg_pct: numOrNull("#cf-px-chg"),
        cluster_above: numOrNull("#cf-cluster-above"),
        cluster_below: numOrNull("#cf-cluster-below"),
        pa_long: $("#cf-pa-long").checked,
        pa_short: $("#cf-pa-short").checked,
      });
      renderConfluenceResult(res);
    } catch (e) {
      console.error(e);
    }
  }

  // ---------- Position Sizer Tab ----------
  function fillSizer(mode) {
    const a = state.analysis;
    if (!a || !a.ticker.mark_price) return;
    const h1 = a.rows.find((r) => r.tf === "1h") || {};
    const px = a.ticker.mark_price;
    const atr = h1.atr || px * 0.008;
    const digits = px < 10 ? 4 : px < 200 ? 3 : 2;
    if (mode === "long") {
      $("#sz-entry").value = px.toFixed(digits);
      $("#sz-stop").value = (px - atr * 1.2).toFixed(digits);
      $("#sz-target").value = (px + atr * 2.4).toFixed(digits);
    } else if (mode === "short") {
      $("#sz-entry").value = px.toFixed(digits);
      $("#sz-stop").value = (px + atr * 1.2).toFixed(digits);
      $("#sz-target").value = (px - atr * 2.4).toFixed(digits);
    } else if (mode === "struct" && a.structure) {
      $("#sz-entry").value = px.toFixed(digits);
      $("#sz-stop").value = a.structure.support.toFixed(digits);
      $("#sz-target").value = a.structure.resistance.toFixed(digits);
    }
    calcPositionSize();
  }

  async function calcPositionSize() {
    const equity = Number($("#sz-equity").value);
    const fx = Number($("#sz-fx").value) || 88;
    const risk = Number($("#sz-risk").value);
    const lev = Number($("#sz-lev").value);
    const entry = Number($("#sz-entry").value);
    const stop = Number($("#sz-stop").value);
    const tgtRaw = $("#sz-target").value.trim();
    const target = tgtRaw === "" ? null : Number(tgtRaw);
    if (!(equity > 0 && risk > 0 && entry > 0 && stop > 0)) return;

    try {
      const res = await apiPost("/api/position-size", {
        equity,
        currency: state.currency,
        usd_inr: fx,
        risk_pct: risk,
        leverage: lev,
        entry,
        stop,
        target,
      });
      if (res.error) {
        $("#sz-output").innerHTML = `<div class="warning-box bad">${escapeHtml(res.error)}</div>`;
        return;
      }
      const badge = $("#sz-side-badge");
      badge.className = `signal-tag ${tagClass(res.side)}`;
      badge.textContent = `${res.side} · ${lev}x`;

      $("#sz-output").innerHTML = `
        <div class="size-metrics">
          <div class="size-box">
            <div class="lbl">Risk Amount</div>
            <div class="val">₹${Number(res.risk_inr).toLocaleString("en-IN")}</div>
            <div class="sub">$${Number(res.risk_usd).toFixed(2)}</div>
          </div>
          <div class="size-box">
            <div class="lbl">Position Notional</div>
            <div class="val">$${Number(res.notional).toLocaleString("en-US", { maximumFractionDigits: 2 })}</div>
            <div class="sub">₹${Number(res.notional_inr).toLocaleString("en-IN", { maximumFractionDigits: 0 })}</div>
          </div>
          <div class="size-box">
            <div class="lbl">Required Margin</div>
            <div class="val">₹${Number(res.margin_inr).toLocaleString("en-IN", { maximumFractionDigits: 0 })}</div>
            <div class="sub">$${Number(res.margin).toFixed(2)}</div>
          </div>
          <div class="size-box">
            <div class="lbl">Contract Quantity</div>
            <div class="val">${res.qty}</div>
            <div class="sub">${state.symbol}</div>
          </div>
          <div class="size-box">
            <div class="lbl">Stop Distance</div>
            <div class="val short-text">${res.stop_dist_pct}%</div>
            <div class="sub">Liq ≈ ${res.liq_dist_approx_pct}% (${fmtPrice(res.liq_price_approx)})</div>
          </div>
          <div class="size-box">
            <div class="lbl">Risk : Reward</div>
            <div class="val long-text">${res.rr != null ? `1 : ${res.rr}` : "—"}</div>
            <div class="sub">${res.reward_inr != null ? `Target ₹${Number(res.reward_inr).toLocaleString("en-IN")}` : "Add TP to compute"}</div>
          </div>
        </div>
        <div class="warning-box ${res.stop_inside_liq ? "ok" : "bad"}">
          ${res.stop_inside_liq ? "✓ Safe buffer: Stop-loss triggers well before estimated isolated liquidation." : `⚠ ${escapeHtml(res.warning)}`}
        </div>`;
    } catch (e) {
      console.error(e);
    }
  }

  // ---------- Paper Trading Tab ----------
  function renderPaper() {
    const p = state.paper;
    if (!p) return;
    const st = p.stats || {};
    $("#paper-sync-info").textContent = `Last bot run: ${p.last_run_utc || "—"} (${p.last_run_source || "local"})`;
    $("#paper-best-worst").textContent = st.best_trade
      ? `Best: ${st.best_trade.symbol} ${fmtSignedPct(st.best_trade.pnl_pct)} · Worst: ${st.worst_trade.symbol} ${fmtSignedPct(st.worst_trade.pnl_pct)}`
      : "—";

    const kpis = [
      ["Closed Trades", st.total_trades ?? 0, ""],
      ["Win Rate", `${st.win_rate ?? 0}%`, st.win_rate >= 50 ? "long-text" : "amber-text"],
      ["Cumulative PnL", fmtSignedPct(st.cum_pnl_pct), (st.cum_pnl_pct || 0) >= 0 ? "long-text" : "short-text"],
      ["Max Drawdown", `-${st.max_drawdown_pct ?? 0}%`, "short-text"],
      ["Profit Factor", st.profit_factor ?? "—", (st.profit_factor || 0) >= 1 ? "long-text" : "short-text"],
      ["Open uPnL", fmtSignedPct(st.open_unrealized_pct), (st.open_unrealized_pct || 0) >= 0 ? "long-text" : "short-text"],
    ];
    $("#paper-kpis").innerHTML = kpis
      .map(([lbl, val, cls]) => `<div class="kpi-card"><span class="kpi-label">${lbl}</span><span class="kpi-val mono ${cls}">${val}</span></div>`)
      .join("");

    // Open trades
    const otBody = $("#open-trades-tbody");
    if (!p.open_trades.length) {
      otBody.innerHTML = `<tr><td colspan="7" class="empty-cell">No open paper positions</td></tr>`;
    } else {
      otBody.innerHTML = p.open_trades
        .map((t) => `
          <tr>
            <td class="mono"><strong>${t.symbol}</strong><div class="muted-sm" style="font-family:var(--font-sans);font-size:10.5px;">${escapeHtml(t.entry_style || "—")}</div></td>
            <td class="mono">${t.tf}</td>
            <td><span class="signal-tag ${tagClass(t.side)}">${t.side}</span></td>
            <td class="mono">${fmtPrice(t.entry, t.symbol)}</td>
            <td class="mono">${fmtPrice(t.live_price, t.symbol)}</td>
            <td class="mono muted-sm">${fmtPrice(t.stop_loss, t.symbol)} / ${fmtPrice(t.take_profit, t.symbol)}</td>
            <td class="mono ${t.unrealized_pnl_pct >= 0 ? "long-text" : "short-text"}">${fmtSignedPct(t.unrealized_pnl_pct)}</td>
          </tr>`)
        .join("");
    }

    // ML Signals
    const sigBody = $("#ml-signals-tbody");
    sigBody.innerHTML = (p.signals || [])
      .map((s) => {
        const lp = Math.round((s.long_p || 0) * 100);
        const sp = Math.round((s.short_p || 0) * 100);
        return `
          <tr>
            <td class="mono"><strong>${s.symbol}</strong></td>
            <td class="mono">${s.tf}</td>
            <td><span class="signal-tag ${tagClass(s.side || "HOLD")}">${s.side || "HOLD"}</span></td>
            <td><div class="prob-cell mono"><div class="prob-bar"><span style="width:${lp}%;background:var(--long)"></span></div>${lp}%</div></td>
            <td><div class="prob-cell mono"><div class="prob-bar"><span style="width:${sp}%;background:var(--short)"></span></div>${sp}%</div></td>
            <td class="muted-sm">${escapeHtml(s.style || s.veto || "—")}</td>
          </tr>`;
      })
      .join("");

    // Breakdown
    const symRows = (p.by_symbol || [])
      .map((b) => `<tr><td class="mono"><strong>${b.symbol}</strong></td><td class="mono">${b.trades}</td><td class="mono">${b.win_rate}%</td><td class="mono ${b.pnl_pct >= 0 ? "long-text" : "short-text"}">${fmtSignedPct(b.pnl_pct)}</td></tr>`)
      .join("");
    const tfRows = (p.by_tf || [])
      .map((b) => `<tr><td class="mono"><strong>${b.tf}</strong></td><td class="mono">${b.trades}</td><td class="mono">${b.win_rate}%</td><td class="mono ${b.pnl_pct >= 0 ? "long-text" : "short-text"}">${fmtSignedPct(b.pnl_pct)}</td></tr>`)
      .join("");
    const exitItems = Object.entries(p.by_exit || {})
      .map(([k, v]) => `<span class="signal-tag neutral">${k.replace(/_/g, " ")}: ${v}</span>`)
      .join(" ");

    $("#breakdown-panel").className = "";
    $("#breakdown-panel").innerHTML = `
      <div class="checklist-grid" style="margin-bottom:10px;">
        <table class="data-table"><thead><tr><th>Asset</th><th>Trades</th><th>WR</th><th>PnL%</th></tr></thead><tbody>${symRows}</tbody></table>
        <table class="data-table"><thead><tr><th>TF</th><th>Trades</th><th>WR</th><th>PnL%</th></tr></thead><tbody>${tfRows}</tbody></table>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
        <span class="muted-sm">Exits:</span>${exitItems}
      </div>`;

    renderHistoryTable();
    drawEquityCurve();
  }

  function renderHistoryTable() {
    const p = state.paper;
    if (!p) return;
    const filt = $("#history-filter").value;
    const rows = (p.recent_history || []).filter((r) => filt === "ALL" || r.symbol === filt);
    $("#history-tbody").innerHTML = rows.length
      ? rows
          .map((t) => `
            <tr>
              <td class="mono muted-sm">${(t.closed_at || "").slice(5, 10)}</td>
              <td class="mono"><strong>${t.symbol}</strong></td>
              <td class="mono">${t.tf}</td>
              <td><span class="signal-tag ${tagClass(t.side)}">${t.side}</span></td>
              <td class="mono">${fmtPrice(t.entry, t.symbol)}</td>
              <td class="mono">${fmtPrice(t.exit_price, t.symbol)}</td>
              <td class="mono ${(t.pnl_pct || 0) >= 0 ? "long-text" : "short-text"}">${fmtSignedPct(t.pnl_pct)}</td>
            </tr>`)
          .join("")
      : `<tr><td colspan="7" class="empty-cell">No trades matching filter</td></tr>`;
  }

  function drawEquityCurve() {
    const canvas = $("#equity-chart");
    const curve = state.paper?.equity_curve;
    if (!canvas || !curve || !curve.length) return;

    const { ctx, w, h } = setupCanvasDPI(canvas);
    ctx.clearRect(0, 0, w, h);

    const padL = 16, padR = 62, padT = 16, padB = 24;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;

    const vals = curve.map((d) => d.cum_pnl_pct);
    const minV = Math.min(0, ...vals) - 3;
    const maxV = Math.max(0, ...vals) + 3;
    const xOf = (i) => padL + (i / Math.max(1, curve.length - 1)) * plotW;
    const yOf = (v) => padT + ((maxV - v) / (maxV - minV)) * plotH;

    // Zero line
    const y0 = Math.round(yOf(0)) + 0.5;
    ctx.strokeStyle = "rgba(138, 151, 168, 0.3)";
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(padL, y0);
    ctx.lineTo(w - padR, y0);
    ctx.stroke();
    ctx.setLineDash([]);

    // Y labels
    ctx.font = "10.5px 'JetBrains Mono', monospace";
    ctx.fillStyle = "#6c798a";
    ctx.textAlign = "left";
    for (let g = 0; g <= 4; g++) {
      const v = minV + ((maxV - minV) * g) / 4;
      const y = yOf(v);
      ctx.fillText(`${v >= 0 ? "+" : ""}${v.toFixed(0)}%`, w - padR + 6, y + 3.5);
    }

    // Area + line
    const lastV = vals[vals.length - 1];
    const lineColor = lastV >= 0 ? "#10b981" : "#ef4444";
    const fillGrad = ctx.createLinearGradient(0, padT, 0, padT + plotH);
    fillGrad.addColorStop(0, lastV >= 0 ? "rgba(16, 185, 129, 0.22)" : "rgba(239, 68, 68, 0.22)");
    fillGrad.addColorStop(1, "rgba(10, 14, 20, 0.0)");

    ctx.beginPath();
    ctx.moveTo(xOf(0), y0);
    curve.forEach((d, i) => ctx.lineTo(xOf(i), yOf(d.cum_pnl_pct)));
    ctx.lineTo(xOf(curve.length - 1), y0);
    ctx.closePath();
    ctx.fillStyle = fillGrad;
    ctx.fill();

    ctx.strokeStyle = lineColor;
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    curve.forEach((d, i) => {
      const x = xOf(i), y = yOf(d.cum_pnl_pct);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Start / End dates
    ctx.fillStyle = "#6c798a";
    ctx.textAlign = "left";
    ctx.fillText(curve[0].t, padL, h - 7);
    ctx.textAlign = "right";
    ctx.fillText(curve[curve.length - 1].t, w - padR, h - 7);
  }

  // ---------- Navigation & Loading ----------
  function switchTab(tab) {
    state.tab = tab;
    $$(".nav-tab").forEach((b) => {
      const act = b.dataset.tab === tab;
      b.classList.toggle("active", act);
      b.setAttribute("aria-selected", String(act));
    });
    $$(".view").forEach((v) => v.classList.remove("active"));
    $(`#view-${tab}`).classList.add("active");
    if (tab === "overview") requestAnimationFrame(drawChart);
    if (tab === "paper") {
      if (!state.paper) loadPaper();
      else requestAnimationFrame(drawEquityCurve);
    }
    if (tab === "sizer" && !$("#sz-entry").value) fillSizer("long");
  }

  async function loadOverview() {
    try {
      state.overview = await apiGet("/api/overview");
      renderOverview();
    } catch (e) {
      $("#asset-strip").innerHTML = `<div class="asset-strip-loading">Failed to load Delta feeds: ${escapeHtml(e.message)}</div>`;
    }
  }

  async function loadSymbolData(resetView = false) {
    try {
      const [analysis, chart] = await Promise.all([
        apiGet(`/api/analysis/${state.symbol}`),
        apiGet(`/api/chart/${state.symbol}?tf=${state.tf}`),
      ]);
      state.analysis = analysis;
      state.chartData = chart;
      renderAnalysis();
      if (resetView || state.viewEnd === 0) resetChartView();
      else drawChart();
    } catch (e) {
      console.error("Symbol data error:", e);
    }
  }

  async function loadChartOnly() {
    try {
      state.chartData = await apiGet(`/api/chart/${state.symbol}?tf=${state.tf}`);
      resetChartView();
    } catch (e) {
      console.error("Chart error:", e);
    }
  }

  async function loadPaper() {
    try {
      state.paper = await apiGet("/api/paper-trading");
      renderPaper();
    } catch (e) {
      console.error("Paper error:", e);
    }
  }

  async function refreshAll() {
    const btn = $("#btn-refresh");
    btn.classList.add("spinning");
    await Promise.all([loadOverview(), loadSymbolData(false), state.tab === "paper" ? loadPaper() : Promise.resolve()]);
    btn.classList.remove("spinning");
  }

  // ---------- Init ----------
  function init() {
    updateClock();
    setInterval(updateClock, 1000);

    $$(".nav-tab").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
    $$(".tf-btn").forEach((b) => {
      b.addEventListener("click", () => {
        const prevTf = state.tf;
        $$(".tf-btn").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        state.tf = b.dataset.tf;
        loadChartOnly(prevTf);
      });
    });

    const overlayMap = {
      "#opt-ema": "ema",
      "#opt-bb": "bb",
      "#opt-sr": "sr",
      "#opt-fc": "fc",
      "#opt-vol": "vol",
      "#opt-rsi": "rsi",
    };
    Object.entries(overlayMap).forEach(([sel, key]) => {
      $(sel).addEventListener("change", (e) => {
        state.overlays[key] = e.target.checked;
        drawChart();
      });
    });

    $("#btn-reset-zoom").addEventListener("click", resetChartView);
    $("#btn-refresh").addEventListener("click", refreshAll);

    // Confluence controls
    $("#btn-seed-confluence").addEventListener("click", seedConfluenceFromAnalysis);
    $$("#confluence-form input").forEach((el) => el.addEventListener("input", evaluateConfluence));
    $$("#confluence-form input[type='checkbox']").forEach((el) => el.addEventListener("change", evaluateConfluence));

    // Sizer controls
    $("#curr-inr").addEventListener("click", () => {
      state.currency = "INR";
      $("#curr-inr").classList.add("active");
      $("#curr-usd").classList.remove("active");
      $("#sz-equity-label").textContent = "Account Equity (INR)";
      calcPositionSize();
    });
    $("#curr-usd").addEventListener("click", () => {
      state.currency = "USD";
      $("#curr-usd").classList.add("active");
      $("#curr-inr").classList.remove("active");
      $("#sz-equity-label").textContent = "Account Equity (USD)";
      if (Number($("#sz-equity").value) > 5000) $("#sz-equity").value = "170";
      calcPositionSize();
    });
    $("#sz-fill-long").addEventListener("click", () => fillSizer("long"));
    $("#sz-fill-short").addEventListener("click", () => fillSizer("short"));
    $("#sz-fill-struct").addEventListener("click", () => fillSizer("struct"));
    $$("#sizer-form input").forEach((el) => el.addEventListener("input", calcPositionSize));

    $("#history-filter").addEventListener("change", renderHistoryTable);

    bindChartEvents();
    loadOverview();
    loadSymbolData(true);
    loadPaper();

    // Gentle auto-refresh every 45s
    setInterval(() => {
      loadOverview();
      if (state.tab === "overview") loadSymbolData(false);
    }, 45000);
  }

  document.addEventListener("DOMContentLoaded", init);
})();
