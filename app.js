/**
 * Delta Exchange India - Live DelexCryptOSBot Frontend Controller
 * Powered by Starlette + delex_bot Python Engine (/api/*)
 */

const uiState = {
  activeView: 'dashboard',
  tradeMode: 'paper', // 'paper' | 'live'
  lotSize: 10,
  chartZoom: 1.0,
  lastPayload: null,
  tradeRows: [],
  pollTimer: null,
  pushLoaded: false,
};

document.addEventListener('DOMContentLoaded', () => {
  initDefaultExpiry();
  setupEventListeners();
  fetchBackendStatus();
  fetchPublicMarketData(true); // silent initial sync of live BTC spot price
  uiState.pollTimer = setInterval(fetchBackendStatus, 1500);
  window.addEventListener('resize', () => {
    renderPayoffChart(uiState.lastPayload ? uiState.lastPayload.analysis : null);
  });
});

function initDefaultExpiry() {
  const expInput = document.getElementById('expiry-date-input');
  if (!expInput) return;
  const now = new Date();
  // Rollover after 17:30 IST
  const istOffset = 330 * 60000;
  const istNow = new Date(now.getTime() + (now.getTimezoneOffset() * 60000) + istOffset);
  if (istNow.getHours() > 17 || (istNow.getHours() === 17 && istNow.getMinutes() >= 30)) {
    istNow.setDate(istNow.getDate() + 1);
  }
  const yyyy = istNow.getFullYear();
  const mm = String(istNow.getMonth() + 1).padStart(2, '0');
  const dd = String(istNow.getDate()).padStart(2, '0');
  expInput.value = `${yyyy}-${mm}-${dd}`;

  const lotInput = document.getElementById('lot-size-input');
  if (lotInput) lotInput.value = uiState.lotSize;
}

function setupEventListeners() {
  document.getElementById('nav-landing-btn')?.addEventListener('click', () => switchView('landing'));
  document.getElementById('nav-dashboard-btn')?.addEventListener('click', () => switchView('dashboard'));
  document.getElementById('hero-launch-btn')?.addEventListener('click', () => switchView('dashboard'));
  document.getElementById('hero-paper-btn')?.addEventListener('click', () => {
    setTradeMode('paper');
    switchView('dashboard');
  });

  document.querySelectorAll('.side-nav-item').forEach((item) => {
    item.addEventListener('click', () => {
      document.querySelectorAll('.side-nav-item').forEach((el) => el.classList.remove('active'));
      item.classList.add('active');
      handleSidebarTab(item.dataset.tab);
    });
  });

  // Start / Stop / Close All
  document.getElementById('btn-start-bot')?.addEventListener('click', startBot);
  document.getElementById('btn-stop-bot')?.addEventListener('click', stopBot);

  const closeAllModal = document.getElementById('modal-close-all');
  document.getElementById('btn-close-all')?.addEventListener('click', () => closeAllModal?.classList.remove('hidden'));
  document.getElementById('btn-cancel-close')?.addEventListener('click', () => closeAllModal?.classList.add('hidden'));
  document.getElementById('btn-confirm-close')?.addEventListener('click', () => {
    closeAllModal?.classList.add('hidden');
    closeAllPositions();
  });

  // Lot Size Controls (step 10, matching delex_bot)
  const lotInput = document.getElementById('lot-size-input');
  document.getElementById('lot-minus')?.addEventListener('click', () => {
    uiState.lotSize = Math.max(10, uiState.lotSize - 10);
    if (lotInput) lotInput.value = uiState.lotSize;
  });
  document.getElementById('lot-plus')?.addEventListener('click', () => {
    const maxLots = uiState.tradeMode === 'live' ? 100 : 100000;
    uiState.lotSize = Math.min(maxLots, uiState.lotSize + 10);
    if (lotInput) lotInput.value = uiState.lotSize;
  });
  lotInput?.addEventListener('change', (e) => {
    const maxLots = uiState.tradeMode === 'live' ? 100 : 100000;
    const val = parseInt(e.target.value, 10) || 10;
    uiState.lotSize = Math.max(10, Math.min(maxLots, val));
    lotInput.value = uiState.lotSize;
  });

  // Paper / Live Mode Toggle
  document.getElementById('tab-paper-trade')?.addEventListener('click', () => setTradeMode('paper'));
  document.getElementById('tab-live-trade')?.addEventListener('click', () => setTradeMode('live'));

  // Config Modal
  const configModal = document.getElementById('modal-config');
  document.getElementById('btn-config')?.addEventListener('click', () => configModal?.classList.remove('hidden'));
  document.getElementById('btn-close-config')?.addEventListener('click', () => configModal?.classList.add('hidden'));
  document.getElementById('btn-save-config')?.addEventListener('click', () => {
    configModal?.classList.add('hidden');
    showToast('Configuration applied', 'success');
  });

  document.getElementById('btn-test-feed')?.addEventListener('click', () => fetchPublicMarketData(false));
  document.getElementById('btn-validate-keys')?.addEventListener('click', authenticateLive);
  document.getElementById('btn-save-push')?.addEventListener('click', () => savePushSettings(false));
  document.getElementById('btn-test-push')?.addEventListener('click', () => savePushSettings(true));
  document.getElementById('btn-refresh-exchange')?.addEventListener('click', refreshExchangeState);
  document.getElementById('live-confirm-checkbox')?.addEventListener('change', () => {
    if (uiState.lastPayload) applyBackendState(uiState.lastPayload);
  });

  // Excel Download (real 8-sheet .xlsx from backend)
  document.getElementById('btn-download-excel')?.addEventListener('click', downloadExcel);
  document.getElementById('btn-table-download')?.addEventListener('click', downloadExcel);

  // Table Filters
  document.getElementById('table-search')?.addEventListener('input', renderTradeTable);
  document.getElementById('filter-status')?.addEventListener('change', renderTradeTable);

  // Chart Zoom
  document.getElementById('chart-zoom-in')?.addEventListener('click', () => {
    if (uiState.chartZoom < 2.0) {
      uiState.chartZoom += 0.2;
      renderPayoffChart(uiState.lastPayload ? uiState.lastPayload.analysis : null);
    }
  });
  document.getElementById('chart-zoom-out')?.addEventListener('click', () => {
    if (uiState.chartZoom > 0.6) {
      uiState.chartZoom -= 0.2;
      renderPayoffChart(uiState.lastPayload ? uiState.lastPayload.analysis : null);
    }
  });

  // Refresh Button
  document.getElementById('btn-refresh')?.addEventListener('click', () => {
    fetchBackendStatus();
    fetchPublicMarketData();
  });
}

// ======================== BACKEND API CALLS ========================

async function fetchBackendStatus() {
  try {
    const res = await fetch(`/api/status?mode=${uiState.tradeMode}`);
    if (!res.ok) return;
    const data = await res.json();
    uiState.lastPayload = data;
    applyBackendState(data);
  } catch (err) {
    console.warn('Status poll error:', err);
  }
}

async function fetchPublicMarketData(silent = false) {
  const latencyEl = document.getElementById('cfg-feed-latency');
  const statusText = document.getElementById('cfg-feed-status-text');
  try {
    const res = await fetch('/api/market');
    const data = await res.json();
    if (!res.ok || !data.ok) {
      if (!silent) showToast(`Market fetch failed: ${data.error || 'Unknown error'}`, 'warning');
      return;
    }
    const fmtSpot = `$${Number(data.spot).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    const fmtMark = `$${Number(data.mark).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    const pSpot = document.getElementById('cfg-preview-spot');
    const pMark = document.getElementById('cfg-preview-mark');
    const pVol = document.getElementById('cfg-preview-vol');
    if (pSpot) pSpot.innerText = fmtSpot;
    if (pMark) pMark.innerText = fmtMark;
    if (pVol) pVol.innerText = data.volume_24h;
    if (latencyEl) latencyEl.innerText = `Ping: ${data.latency_ms}ms`;
    if (statusText) statusText.innerText = 'Delta India Public Feed: Active';

    const spotEl = document.getElementById('metric-spot-price');
    if (spotEl && (!uiState.lastPayload || !uiState.lastPayload.spot)) {
      spotEl.innerText = Number(data.spot).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    if (!silent) {
      showToast(`Delta India Market Synced · BTC ${fmtSpot} (${data.latency_ms}ms)`, 'success');
    }
  } catch (err) {
    if (!silent) showToast(`Network error fetching Delta India ticker: ${err.message}`, 'warning');
  }
}

async function refreshExchangeState() {
  try {
    const res = await fetch('/api/refresh-exchange', { method: 'POST' });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showToast(data.error || 'Could not refresh exchange state', 'warning');
      return;
    }
    showToast('Exchange wallet & positions refreshed', 'success');
    fetchBackendStatus();
  } catch (err) {
    showToast(`Exchange refresh error: ${err.message}`, 'warning');
  }
}

async function authenticateLive() {
  const uid = document.getElementById('cfg-user-id')?.value.trim() || '';
  const key = document.getElementById('cfg-api-key')?.value.trim() || '';
  const secret = document.getElementById('cfg-api-secret')?.value.trim() || '';

  if (!key || !secret) {
    showToast('API Key and API Secret Key are required for Live Trade.', 'warning');
    return;
  }

  try {
    const res = await fetch('/api/connect', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode: 'live', uid, key, secret }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showToast(data.error || 'Authentication failed', 'warning');
      return;
    }
    showToast('Live Production authentication succeeded!', 'success');
    fetchBackendStatus();
  } catch (err) {
    showToast(`Auth request failed: ${err.message}`, 'warning');
  }
}

async function startBot() {
  const lots = parseInt(document.getElementById('lot-size-input')?.value, 10) || uiState.lotSize;
  const expiry = document.getElementById('expiry-date-input')?.value || '';
  try {
    const res = await fetch('/api/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode: uiState.tradeMode, lots, expiry }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showToast(data.error || 'Could not start bot', 'warning');
      return;
    }
    showToast(`Bot started in ${uiState.tradeMode.toUpperCase()} mode (${lots} lots)`, 'success');
    fetchBackendStatus();
  } catch (err) {
    showToast(`Start error: ${err.message}`, 'warning');
  }
}

async function stopBot() {
  try {
    const res = await fetch('/api/stop', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode: uiState.tradeMode, reason: 'Stop Bot confirmed' }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showToast(data.error || 'Could not stop bot', 'warning');
      return;
    }
    showToast('Bot stopped and open positions closed.', 'warning');
    fetchBackendStatus();
  } catch (err) {
    showToast(`Stop error: ${err.message}`, 'warning');
  }
}

async function closeAllPositions() {
  try {
    const res = await fetch('/api/close-all', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode: uiState.tradeMode, reason: 'Close All Positions confirmed' }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showToast(data.error || 'Close All failed', 'warning');
      return;
    }
    showToast('All positions closed & reconciled.', 'warning');
    fetchBackendStatus();
  } catch (err) {
    showToast(`Close All error: ${err.message}`, 'warning');
  }
}

async function savePushSettings(sendTest) {
  const topic = document.getElementById('cfg-ntfy-topic')?.value.trim() || '';
  const enabled = Boolean(document.getElementById('cfg-ntfy-enabled')?.checked);
  try {
    const res = await fetch('/api/push', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic, enabled, test: sendTest }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showToast(data.error || 'Push settings error', 'warning');
      return;
    }
    showToast(data.message || 'Push settings updated', 'success');
  } catch (err) {
    showToast(`Push error: ${err.message}`, 'warning');
  }
}

function downloadExcel() {
  window.location.href = `/api/excel?mode=${uiState.tradeMode}`;
  showToast('Downloading 8-sheet Excel trade archive...', 'info');
}

// ======================== UI STATE SYNCHRONIZATION ========================

function fmtSignedMoney(val) {
  if (val === null || val === undefined || isNaN(val)) return '—';
  const num = Number(val);
  return `${num < 0 ? '-$' : '+$'}${Math.abs(num).toFixed(2)}`;
}

function applyBackendState(data) {
  const s = data.state || {};
  const phase = s.phase || 'idle';
  const running = Boolean(data.running);
  const connected = Boolean(data.connected);

  // Header status pill
  const statusPill = document.getElementById('bot-status-pill');
  const statusText = document.getElementById('bot-status-text');
  const statusIcon = document.getElementById('bot-status-icon');
  if (running) {
    if (statusPill) statusPill.className = 'flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-950/80 border border-emerald-500/40 text-emerald-300';
    if (statusText) statusText.innerText = `Bot Status : Running (${phase.toUpperCase()})`;
    if (statusIcon) statusIcon.className = 'w-2.5 h-2.5 rounded-full bg-emerald-400 status-pulse';
  } else {
    if (statusPill) statusPill.className = 'flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-slate-900 border border-slate-700 text-slate-300';
    if (statusText) statusText.innerText = `Bot Status : ${phase.toUpperCase()}`;
    if (statusIcon) statusIcon.className = 'w-2.5 h-2.5 rounded-full bg-slate-400';
  }

  // Connection badge
  const connBadge = document.getElementById('header-conn-badge');
  const connText = document.getElementById('header-conn-text');
  if (connBadge && connText) {
    if (connected) {
      connBadge.className = 'hidden lg:flex items-center gap-1.5 text-xs font-medium text-emerald-400 bg-emerald-950/40 border border-emerald-500/20 px-2.5 py-1 rounded-full';
      connText.innerText = `Connected (${data.data_health})`;
    } else {
      connBadge.className = 'hidden lg:flex items-center gap-1.5 text-xs font-medium text-amber-400 bg-amber-950/40 border border-amber-500/20 px-2.5 py-1 rounded-full';
      connText.innerText = 'Offline';
    }
  }

  // Timestamp
  const tsEl = document.getElementById('live-timestamp');
  if (tsEl) tsEl.innerText = new Date().toLocaleTimeString('en-GB') + ' IST';

  // Populate push config once
  if (!uiState.pushLoaded && data.push) {
    const tEl = document.getElementById('cfg-ntfy-topic');
    const eEl = document.getElementById('cfg-ntfy-enabled');
    if (tEl) tEl.value = data.push.topic || '';
    if (eEl) eEl.checked = Boolean(data.push.enabled);
    uiState.pushLoaded = true;
  }

  // 6 KPI Cards
  const netPnL = Number(data.net_pnl || 0);
  const liqPnL = Number(data.liquidation_pnl || netPnL);
  const analysis = data.analysis;

  const netEl = document.getElementById('metric-net-pnl');
  if (netEl) {
    netEl.innerText = fmtSignedMoney(netPnL);
    netEl.className = `text-2xl font-bold mono ${netPnL >= 0 ? 'text-emerald-400' : 'text-rose-400'}`;
  }

  const maxProfit = analysis ? analysis.max_profit : s.fly_max_profit;
  const maxLoss = analysis ? analysis.max_loss : (s.fly_max_loss != null ? -Math.abs(s.fly_max_loss) : null);

  const mpEl = document.getElementById('metric-max-profit');
  if (mpEl) mpEl.innerText = maxProfit != null ? fmtSignedMoney(maxProfit) : '—';

  const mlEl = document.getElementById('metric-max-loss');
  if (mlEl) mlEl.innerText = maxLoss != null ? fmtSignedMoney(maxLoss) : (phase === 'strangle' ? 'Unlimited' : '—');

  const stopVal = phase === 'ironfly' ? s.active_profit_floor : s.strangle_loss_stop;
  const targetVal = s.overall_profit_target;

  const slEl = document.getElementById('metric-stop-loss');
  const slSub = document.getElementById('metric-stop-sub');
  if (slEl) slEl.innerText = stopVal != null ? fmtSignedMoney(stopVal) : '—';
  if (slSub) slSub.innerText = phase === 'ironfly' ? 'Protected floor' : '50% credit stop';

  const tpEl = document.getElementById('metric-take-profit');
  const tpSub = document.getElementById('metric-take-sub');
  if (tpEl) tpEl.innerText = targetVal != null ? fmtSignedMoney(targetVal) : '—';
  if (tpSub) tpSub.innerText = '30% overall target';

  const bookedVal = (phase === 'closed' && s.final != null)
    ? Number(s.final)
    : Number(data.booked_strangle_profit || 0);
  const bpEl = document.getElementById('metric-booked-profit');
  const bpSub = document.getElementById('metric-booked-sub');
  if (bpEl) {
    bpEl.innerText = fmtSignedMoney(bookedVal);
    bpEl.className = `text-2xl font-bold mono ${bookedVal >= 0 ? 'text-emerald-400' : 'text-rose-400'}`;
  }
  if (bpSub) {
    bpSub.innerText = phase === 'closed' ? 'Final realised P&L' : (phase === 'ironfly' ? 'Booked Strangle (SGL)' : 'Realised so far');
  }

  // Strategy Ribbon
  const spotEl = document.getElementById('metric-spot-price');
  if (spotEl && data.spot > 0) {
    spotEl.innerText = Number(data.spot).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  const ribExp = document.getElementById('ribbon-expiry');
  if (ribExp) ribExp.innerText = s.expiry || '—';

  const ribStrat = document.getElementById('ribbon-strategy');
  if (ribStrat) {
    ribStrat.innerText = phase === 'ironfly' ? 'Iron Fly (Hedged)' : (phase === 'strangle' ? 'Short Strangle' : phase.toUpperCase());
  }

  const ribRatio = document.getElementById('ribbon-ratio');
  if (ribRatio) ribRatio.innerText = data.ratio != null ? `${data.ratio.toFixed(2)} : 1` : '—';

  const ribBe = document.getElementById('ribbon-breakeven');
  if (ribBe) {
    const be = (analysis && analysis.be && analysis.be.length) ? analysis.be : (s.fly_breakeven || []);
    ribBe.innerText = be.length ? be.map((v) => Math.round(v).toLocaleString()).join(' / ') : '—';
  }

  // Position Risk Monitor
  updateRiskMonitor(liqPnL, stopVal, targetVal);

  // Payoff Chart
  renderPayoffChart(analysis);

  // Trade History Table
  uiState.tradeRows = data.table || [];
  renderTradeTable();

  // Start / Stop button states
  const startBtn = document.getElementById('btn-start-bot');
  const stopBtn = document.getElementById('btn-stop-bot');
  const liveConfirmed = uiState.tradeMode !== 'live' || Boolean(document.getElementById('live-confirm-checkbox')?.checked);
  const startDisabled = running || (uiState.tradeMode === 'live' && (!data.live_trading_enabled || !liveConfirmed));
  if (startBtn) {
    startBtn.disabled = startDisabled;
    startBtn.classList.toggle('opacity-50', startDisabled);
    startBtn.classList.toggle('cursor-not-allowed', startDisabled);
  }
  if (stopBtn) {
    stopBtn.disabled = !running;
    stopBtn.classList.toggle('opacity-50', !running);
    stopBtn.classList.toggle('cursor-not-allowed', !running);
  }

  // Closed trade summary banner
  const closedBanner = document.getElementById('closed-summary-banner');
  if (closedBanner) {
    if (phase === 'closed') {
      closedBanner.classList.remove('hidden');
      const finalVal = Number(s.final || 0);
      const finalEl = document.getElementById('closed-final-pnl');
      const resBadge = document.getElementById('closed-result-badge');
      if (finalEl) {
        finalEl.innerText = fmtSignedMoney(finalVal);
        finalEl.className = `text-xl font-extrabold mono ${finalVal >= 0 ? 'text-emerald-400' : 'text-rose-400'}`;
      }
      if (resBadge) {
        resBadge.innerText = finalVal >= 0 ? 'PROFIT' : 'LOSS';
        resBadge.className = finalVal >= 0
          ? 'px-2.5 py-1 rounded-full text-[10px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
          : 'px-2.5 py-1 rounded-full text-[10px] font-bold bg-rose-500/20 text-rose-300 border border-rose-500/30';
      }
    } else {
      closedBanner.classList.add('hidden');
    }
  }

  // WebSocket status badge
  const wsBadge = document.getElementById('ws-status-badge');
  if (wsBadge) {
    const ws = data.ws_state || 'WAITING';
    const ageStr = data.ws_age != null ? ` (${data.ws_age}s)` : '';
    wsBadge.innerText = `WS: ${ws}${ageStr}`;
    wsBadge.className = ws === 'FRESH'
      ? 'text-[10px] px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-500/30 mono font-normal'
      : 'text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 mono font-normal';
  }

  // Header Paper virtual balance pill
  const paperValEl = document.getElementById('header-paper-val');
  if (paperValEl) {
    const virtualBase = parseFloat(document.getElementById('cfg-paper-balance')?.value) || 10000;
    const displayBal = uiState.tradeMode === 'paper' ? virtualBase + Number(data.net_pnl || 0) : virtualBase;
    paperValEl.innerText = `$${displayBal.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  // Live Safety / Wallet Banner
  const liveBanner = document.getElementById('live-safety-banner');
  if (liveBanner) {
    if (uiState.tradeMode === 'live') {
      liveBanner.classList.remove('hidden');
      const lockNote = document.getElementById('live-lock-note');
      if (lockNote) {
        lockNote.innerText = data.live_trading_enabled
          ? `Live Automation UNLOCKED (Max ${data.live_max_lots} lots) · Reconciliation: ${s.reconciliation_status}`
          : `LIVE ORDER PLACEMENT LOCKED (v2.0.6 safety default). Inspection & reduce-only Close All remain available. Status: ${s.reconciliation_status}`;
      }
      const w = data.wallet;
      const wBal = document.getElementById('live-wallet-bal');
      const wAvail = document.getElementById('live-wallet-avail');
      const wOrderM = document.getElementById('live-wallet-order-margin');
      const wPosM = document.getElementById('live-wallet-pos-margin');
      const ePos = document.getElementById('live-exch-pos');
      if (wBal) wBal.innerText = w && w.balance != null ? `${w.balance.toFixed(2)} ${w.asset}` : (data.wallet_status || '—');
      if (wAvail) wAvail.innerText = w && w.available_balance != null ? `${w.available_balance.toFixed(2)} ${w.asset}` : '—';
      if (wOrderM) wOrderM.innerText = w && w.order_margin != null ? `${w.order_margin.toFixed(2)} ${w.asset}` : '—';
      if (wPosM) wPosM.innerText = w && w.position_margin != null ? `${w.position_margin.toFixed(2)} ${w.asset}` : '—';
      if (ePos) {
        ePos.innerText = data.exchange_snapshot
          ? `${data.exchange_snapshot.position_count} open / ${data.exchange_snapshot.active_order_count} orders`
          : '—';
      }
    } else {
      liveBanner.classList.add('hidden');
    }
  }

  // Execution Logs
  renderLogs(data.logs || []);
}

function updateRiskMonitor(currentPnL, stopVal, targetVal) {
  const curEl = document.getElementById('risk-current-pnl');
  const badgeEl = document.getElementById('risk-current-badge');
  const slEl = document.getElementById('risk-sl-marker');
  const tpEl = document.getElementById('risk-tp-marker');
  const pointerEl = document.getElementById('risk-pointer');
  const distSlEl = document.getElementById('dist-sl-val');
  const distTpEl = document.getElementById('dist-tp-val');
  const utilEl = document.getElementById('risk-util-val');
  const donutEl = document.getElementById('risk-donut-circle');

  if (curEl) {
    curEl.innerText = fmtSignedMoney(currentPnL);
    curEl.className = `text-2xl font-bold mono ${currentPnL >= 0 ? 'text-emerald-400' : 'text-rose-400'}`;
  }
  if (badgeEl) badgeEl.innerText = `Current: ${fmtSignedMoney(currentPnL)}`;

  const sl = stopVal != null ? Number(stopVal) : -50;
  const tp = targetVal != null ? Number(targetVal) : 50;

  if (slEl) slEl.innerText = `▼ Stop/Floor: ${stopVal != null ? fmtSignedMoney(sl) : '—'}`;
  if (tpEl) tpEl.innerText = `Target: ${targetVal != null ? fmtSignedMoney(tp) : '—'} ▲`;

  const range = Math.max(1, tp - sl);
  const pct = Math.max(5, Math.min(95, ((currentPnL - sl) / range) * 100));
  if (pointerEl) pointerEl.style.left = `${pct}%`;

  if (distSlEl) distSlEl.innerText = stopVal != null ? `$${Math.max(0, currentPnL - sl).toFixed(2)}` : '—';
  if (distTpEl) distTpEl.innerText = targetVal != null ? `$${Math.max(0, tp - currentPnL).toFixed(2)}` : '—';

  const util = stopVal != null && currentPnL < 0 && sl < 0
    ? Math.min(100, Math.round((Math.abs(currentPnL) / Math.abs(sl)) * 100))
    : 0;
  if (utilEl) utilEl.innerText = `${util}%`;
  if (donutEl) {
    const circ = 2 * Math.PI * 30;
    donutEl.style.strokeDasharray = `${(util / 100) * circ} ${circ}`;
  }
}

function buildPreviewAnalysis(spot, lots) {
  const center = spot > 0 ? Math.round(spot / 200) * 200 : 59200;
  const wing = 1000;
  const scale = Math.max(1, lots / 100);
  const maxProfit = +(51.70 * scale).toFixed(2);
  const maxLoss = +(-47.90 * scale).toFixed(2);
  const span = 5000 / uiState.chartZoom;
  const minP = center - span;
  const maxP = center + span;
  const xs = [];
  const c = [];
  for (let i = 0; i <= 80; i++) {
    const p = minP + (i / 80) * (maxP - minP);
    xs.push(Math.round(p));
    const dist = Math.abs(p - center);
    if (dist >= wing) {
      c.push(maxLoss);
    } else {
      c.push(+(maxProfit - (dist / wing) * (maxProfit - maxLoss)).toFixed(2));
    }
  }
  const beOffset = Math.round(wing * (maxProfit / (maxProfit - maxLoss)));
  return { xs, c, be: [center - beOffset, center + beOffset], isPreview: true };
}

function renderPayoffChart(analysis) {
  const container = document.getElementById('payoff-chart-svg-container');
  if (!container) return;

  const width = container.clientWidth || 560;
  const height = 240;
  const padding = { top: 25, right: 30, bottom: 35, left: 48 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;

  const spot = (uiState.lastPayload && uiState.lastPayload.spot > 0) ? uiState.lastPayload.spot : 59020.40;
  const chartData = (analysis && analysis.xs && analysis.xs.length)
    ? { ...analysis, isPreview: false }
    : buildPreviewAnalysis(spot, uiState.lotSize);

  const xs = chartData.xs;
  const ys = chartData.c;
  const minPrice = xs[0];
  const maxPrice = xs[xs.length - 1];
  const rawMinY = Math.min(...ys, -10);
  const rawMaxY = Math.max(...ys, 10);
  const padY = Math.max(5, (rawMaxY - rawMinY) * 0.12);
  const minPnL = rawMinY - padY;
  const maxPnL = rawMaxY + padY;

  const scaleX = (p) => padding.left + ((p - minPrice) / Math.max(1, maxPrice - minPrice)) * plotWidth;
  const scaleY = (v) => padding.top + plotHeight - ((v - minPnL) / Math.max(1, maxPnL - minPnL)) * plotHeight;
  const yZero = Math.min(height - padding.bottom, Math.max(padding.top, scaleY(0)));

  const linePts = xs.map((x, i) => `${scaleX(x).toFixed(1)},${scaleY(ys[i]).toFixed(1)}`).join(' ');

  // Build profit (>=0) and loss (<0) area polygons relative to yZero
  const firstX = scaleX(xs[0]).toFixed(1);
  const lastX = scaleX(xs[xs.length - 1]).toFixed(1);
  const areaPts = `${firstX},${yZero.toFixed(1)} ${linePts} ${lastX},${yZero.toFixed(1)}`;

  const spotX = scaleX(Math.min(maxPrice, Math.max(minPrice, spot)));

  const xTicks = 5;
  const priceLabels = Array.from({ length: xTicks }, (_, i) => minPrice + (i / (xTicks - 1)) * (maxPrice - minPrice));
  const yTicks = 5;
  const pnlLabels = Array.from({ length: yTicks }, (_, i) => minPnL + (i / (yTicks - 1)) * (maxPnL - minPnL));

  container.innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" class="payoff-svg select-none">
      <defs>
        <clipPath id="aboveZeroClip">
          <rect x="${padding.left}" y="${padding.top}" width="${plotWidth}" height="${Math.max(0, yZero - padding.top)}"/>
        </clipPath>
        <clipPath id="belowZeroClip">
          <rect x="${padding.left}" y="${yZero}" width="${plotWidth}" height="${Math.max(0, height - padding.bottom - yZero)}"/>
        </clipPath>
      </defs>

      ${pnlLabels.map((val) => `
        <line x1="${padding.left}" y1="${scaleY(val)}" x2="${width - padding.right}" y2="${scaleY(val)}" class="chart-grid-line"/>
        <text x="${padding.left - 6}" y="${scaleY(val) + 3}" fill="#64748b" font-size="9.5" text-anchor="end" font-family="JetBrains Mono">${val.toFixed(0)}</text>
      `).join('')}

      <line x1="${padding.left}" y1="${yZero}" x2="${width - padding.right}" y2="${yZero}" class="chart-zero-line"/>

      <polygon points="${areaPts}" fill="rgba(16, 185, 129, 0.28)" clip-path="url(#aboveZeroClip)"/>
      <polygon points="${areaPts}" fill="rgba(239, 68, 68, 0.28)" clip-path="url(#belowZeroClip)"/>

      <polyline points="${linePts}" fill="none" stroke="#38bdf8" stroke-width="2.2" stroke-linejoin="round"/>

      <line x1="${spotX}" y1="${padding.top}" x2="${spotX}" y2="${height - padding.bottom}" stroke="#e2e8f0" stroke-width="1" stroke-dasharray="3 3"/>

      ${chartData.isPreview ? `
        <g transform="translate(${padding.left + 8}, ${padding.top})">
          <rect width="128" height="18" rx="4" fill="#0f1c34" stroke="#38bdf8" stroke-opacity="0.5" stroke-width="1"/>
          <text x="64" y="12.5" fill="#7dd3fc" font-size="9" font-weight="bold" text-anchor="middle" font-family="JetBrains Mono">PREVIEW (BOT IDLE)</text>
        </g>
      ` : ''}

      ${(chartData.be || []).map((bePrice) => `
        <g transform="translate(${scaleX(bePrice) - 24}, ${yZero - 11})">
          <rect width="48" height="17" rx="3" fill="#1e293b" stroke="#38bdf8" stroke-width="1"/>
          <text x="24" y="11.5" fill="#e2e8f0" font-size="8.5" text-anchor="middle" font-family="JetBrains Mono">${Math.round(bePrice)}</text>
        </g>
      `).join('')}

      <g id="chart-crosshair" class="hidden">
        <line id="crosshair-line" x1="0" y1="${padding.top}" x2="0" y2="${height - padding.bottom}" stroke="#38bdf8" stroke-width="1.2" stroke-dasharray="2 2"/>
        <circle id="crosshair-dot" cx="0" cy="0" r="4" fill="#38bdf8" stroke="#ffffff" stroke-width="1.5"/>
        <g id="crosshair-tooltip" transform="translate(0, 0)">
          <rect width="116" height="40" rx="4" fill="#0b172a" stroke="#38bdf8" stroke-width="1"/>
          <text id="tooltip-price" x="58" y="15" fill="#f8fafc" font-size="10" font-weight="bold" text-anchor="middle" font-family="JetBrains Mono"></text>
          <text id="tooltip-pnl" x="58" y="30" fill="#34d399" font-size="10" font-weight="semibold" text-anchor="middle" font-family="JetBrains Mono"></text>
        </g>
      </g>

      <rect id="chart-mouse-overlay" x="${padding.left}" y="${padding.top}" width="${plotWidth}" height="${plotHeight}" fill="transparent" class="cursor-crosshair"/>

      ${priceLabels.map((p) => `
        <text x="${scaleX(p)}" y="${height - padding.bottom + 16}" fill="#64748b" font-size="9.5" text-anchor="middle" font-family="JetBrains Mono">${(p / 1000).toFixed(1)}K</text>
      `).join('')}

      <text x="${width / 2}" y="${height - 2}" fill="#64748b" font-size="10" font-weight="600" text-anchor="middle">BTC Price (USD)</text>
    </svg>
  `;

  const overlay = document.getElementById('chart-mouse-overlay');
  const crosshair = document.getElementById('chart-crosshair');
  const crosshairLine = document.getElementById('crosshair-line');
  const crosshairDot = document.getElementById('crosshair-dot');
  const crosshairTooltip = document.getElementById('crosshair-tooltip');
  const tooltipPrice = document.getElementById('tooltip-price');
  const tooltipPnL = document.getElementById('tooltip-pnl');

  if (overlay && crosshair) {
    overlay.addEventListener('mousemove', (e) => {
      const rect = overlay.getBoundingClientRect();
      const frac = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
      const idx = Math.min(xs.length - 1, Math.round(frac * (xs.length - 1)));
      const price = xs[idx];
      const pnl = ys[idx];
      const svgX = scaleX(price);
      const svgY = scaleY(pnl);

      crosshair.classList.remove('hidden');
      crosshairLine.setAttribute('x1', svgX);
      crosshairLine.setAttribute('x2', svgX);
      crosshairDot.setAttribute('cx', svgX);
      crosshairDot.setAttribute('cy', svgY);

      tooltipPrice.textContent = `BTC $${Math.round(price).toLocaleString()}`;
      tooltipPnL.textContent = `P&L: ${fmtSignedMoney(pnl)}`;
      tooltipPnL.setAttribute('fill', pnl >= 0 ? '#34d399' : '#f87171');

      const tooltipX = Math.min(width - 122, Math.max(padding.left, svgX - 58));
      const tooltipY = Math.max(6, Math.min(height - 46, svgY - 46));
      crosshairTooltip.setAttribute('transform', `translate(${tooltipX}, ${tooltipY})`);
    });

    overlay.addEventListener('mouseleave', () => crosshair.classList.add('hidden'));
  }
}

function renderTradeTable() {
  const tableBody = document.getElementById('trade-table-body');
  if (!tableBody) return;

  const searchVal = (document.getElementById('table-search')?.value || '').toLowerCase();
  const statusVal = document.getElementById('filter-status')?.value || 'all';

  const filtered = (uiState.tradeRows || []).filter((row) => {
    const contract = String(row['Contract'] || '').toLowerCase();
    const dateStr = String(row['Date'] || '').toLowerCase();
    const isClosed = row['Exit Price'] && row['Exit Price'] !== '-';
    const matchesSearch = contract.includes(searchVal) || dateStr.includes(searchVal);
    const matchesStatus =
      statusVal === 'all' ||
      (statusVal === 'open' && !isClosed) ||
      (statusVal === 'closed' && isClosed);
    return matchesSearch && matchesStatus;
  });

  if (filtered.length === 0) {
    tableBody.innerHTML = `
      <tr>
        <td colspan="12" class="text-center py-8 text-slate-400">
          No trades recorded yet in ${uiState.tradeMode.toUpperCase()} mode.
        </td>
      </tr>
    `;
    return;
  }

  const pnlClass = (val) => {
    if (!val || val === '-') return 'text-slate-400';
    return String(val).startsWith('-') ? 'text-rose-400 font-semibold' : 'text-emerald-400 font-semibold';
  };

  tableBody.innerHTML = filtered.map((row) => `
    <tr class="border-b border-slate-800/80 hover:bg-slate-800/30 transition text-xs font-medium">
      <td class="py-2.5 px-3 text-slate-300 mono whitespace-nowrap">${row['Date']}</td>
      <td class="py-2.5 px-3 font-semibold text-sky-400 mono whitespace-nowrap">${row['Contract']}</td>
      <td class="py-2.5 px-3 text-slate-300 mono">${row['Lot']}</td>
      <td class="py-2.5 px-3 text-slate-300 mono">${row['Delta In']}</td>
      <td class="py-2.5 px-3 text-slate-200 mono">${row['Entry Price']}</td>
      <td class="py-2.5 px-3 text-slate-400 mono">${row['Delta Out']}</td>
      <td class="py-2.5 px-3 text-slate-400 mono">${row['Exit Price']}</td>
      <td class="py-2.5 px-3 mono ${pnlClass(row['Unrealised P&L'])}">${row['Unrealised P&L']}</td>
      <td class="py-2.5 px-3 mono ${pnlClass(row['Realised P&L'])}">${row['Realised P&L']}</td>
      <td class="py-2.5 px-3 mono ${pnlClass(row['Booked Profit'])}">${row['Booked Profit']}</td>
      <td class="py-2.5 px-3 text-slate-300 whitespace-nowrap">${row['Straddle']}</td>
      <td class="py-2.5 px-3 text-slate-300 whitespace-nowrap">${row['Iron Fly']}</td>
    </tr>
  `).join('');
}

function renderLogs(sets) {
  const badge = document.getElementById('log-count-badge');
  const body = document.getElementById('execution-logs-body');
  if (badge) badge.innerText = `${sets.length} trade set(s)`;
  if (!body) return;
  if (!sets.length) {
    body.innerHTML = '<div class="text-slate-500">Waiting for engine activity...</div>';
    return;
  }
  body.innerHTML = sets.map((group) => `
    <div class="border-b border-slate-800/70 pb-2">
      <div class="font-bold text-sky-400 mb-1">${group.heading}</div>
      <div class="space-y-0.5 text-slate-300">${(group.lines || []).slice(0, 15).map((l) => `<div>${l}</div>`).join('')}</div>
    </div>
  `).join('');
}

// ======================== NAVIGATION & HELPERS ========================

function switchView(viewName) {
  uiState.activeView = viewName;
  const landing = document.getElementById('landing-view');
  const dashboard = document.getElementById('dashboard-view');
  const navLanding = document.getElementById('nav-landing-btn');
  const navDash = document.getElementById('nav-dashboard-btn');

  if (viewName === 'landing') {
    landing?.classList.remove('hidden');
    dashboard?.classList.add('hidden');
    navLanding?.classList.add('active', 'bg-blue-600', 'text-white');
    navDash?.classList.remove('active', 'bg-blue-600', 'text-white');
  } else {
    landing?.classList.add('hidden');
    dashboard?.classList.remove('hidden');
    navDash?.classList.add('active', 'bg-blue-600', 'text-white');
    navLanding?.classList.remove('active', 'bg-blue-600', 'text-white');
    renderPayoffChart(uiState.lastPayload ? uiState.lastPayload.analysis : null);
  }
}

function setTradeMode(mode) {
  uiState.tradeMode = mode;
  const tabPaper = document.getElementById('tab-paper-trade');
  const tabLive = document.getElementById('tab-live-trade');
  if (mode === 'paper') {
    if (tabPaper) tabPaper.className = 'nav-tab active px-3.5 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 bg-[#0088ff] text-white shadow-lg';
    if (tabLive) tabLive.className = 'nav-tab px-3.5 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 text-slate-300 hover:text-white transition';
  } else {
    if (tabLive) tabLive.className = 'nav-tab active px-3.5 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 bg-gradient-to-r from-amber-500 to-orange-500 text-white shadow-lg';
    if (tabPaper) tabPaper.className = 'nav-tab px-3.5 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 text-slate-300 hover:text-white transition';
  }
  fetchBackendStatus();
}

function switchConfigTab(tab) {
  ['feed', 'live', 'risk'].forEach((t) => {
    const btn = document.getElementById(`cfg-tab-btn-${t}`);
    const content = document.getElementById(`cfg-tab-${t}`);
    if (t === tab) {
      btn?.classList.add('border-blue-500', 'text-blue-400');
      btn?.classList.remove('border-transparent', 'text-slate-400');
      content?.classList.remove('hidden');
    } else {
      btn?.classList.remove('border-blue-500', 'text-blue-400');
      btn?.classList.add('border-transparent', 'text-slate-400');
      content?.classList.add('hidden');
    }
  });
}

function openConfigTab(tab) {
  document.getElementById('modal-config')?.classList.remove('hidden');
  switchConfigTab(tab);
}

function togglePasswordVisibility(fieldId) {
  const field = document.getElementById(fieldId);
  if (field) field.type = field.type === 'password' ? 'text' : 'password';
}

function handleSidebarTab(tab) {
  if (tab === 'dashboard') switchView('dashboard');
  else if (tab === 'positions') document.getElementById('trade-table-section')?.scrollIntoView({ behavior: 'smooth' });
  else if (tab === 'orders') document.getElementById('execution-logs-section')?.scrollIntoView({ behavior: 'smooth' });
  else if (tab === 'analytics') document.getElementById('payoff-chart-section')?.scrollIntoView({ behavior: 'smooth' });
  else if (tab === 'settings') openConfigTab('live');
  else if (tab === 'help') {
    switchView('landing');
    document.getElementById('landing-faq')?.scrollIntoView({ behavior: 'smooth' });
  }
}

function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;
  const toast = document.createElement('div');
  const borderColor = type === 'success' ? '#10b981' : (type === 'warning' ? '#f59e0b' : '#1e335a');
  toast.className = 'toast';
  toast.style.borderColor = borderColor;
  toast.innerHTML = `<span class="text-xs font-medium text-slate-200">${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    toast.style.transition = 'all 0.3s ease-in';
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}
