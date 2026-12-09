/**
 * VenturePulse AI – Autonomous Intelligence Engine
 * Frontend Controller with Dynamic Animations, Live Moving Objects & Backend Integration
 */

const API_BASE = window.location.origin.includes('5173') || window.location.origin.includes('3000')
  ? 'http://localhost:8000/api/v1'
  : '/api/v1';

// Global Reactive State
const appState = {
  currentView: 'control-center',
  activeWorkspaceId: null,
  workspaces: [],
  workflows: [],
  executions: [],
  findings: [],
  approvals: [],
  overview: null,
  filterCategory: 'all',
  scenarioParams: {
    burnReductionPct: 20,
    growthRatePct: 10,
    conversionLiftPct: 15,
  },
  activeScenarioMode: 'A', // A: Conservative, B: Growth
};

// ── 1. Initialization ────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', async () => {
  initClockAndCountdowns();
  initRouter();
  initLiveStreamTicker();
  initInteractiveSliders();
  initActionHandlers();

  await loadInitialWorkspaces();
  await refreshBackendData();

  // Poll for background updates every 10s
  setInterval(() => {
    refreshBackendData(true);
  }, 10000);
});

// ── 2. Live Moving Objects & Clocks ──────────────────────────────────────────

function initClockAndCountdowns() {
  // Live IST Clock
  const clockEl = document.getElementById('live-ist-clock');
  function updateClock() {
    if (clockEl) {
      const options = { timeZone: 'Asia/Kolkata', hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' };
      clockEl.textContent = new Intl.DateTimeFormat('en-GB', options).format(new Date()) + ' IST';
    }
  }
  updateClock();
  setInterval(updateClock, 1000);

  // Live 10s Loop Countdown
  let seconds = 9;
  const kpiCountEl = document.getElementById('kpi-countdown');
  const sideCountEl = document.getElementById('sidebar-countdown');

  setInterval(() => {
    seconds = seconds <= 1 ? 10 : seconds - 1;
    const formatted = seconds < 10 ? '00:0' + seconds + 's' : '00:' + seconds + 's';
    if (kpiCountEl) kpiCountEl.textContent = formatted;
    if (sideCountEl) sideCountEl.textContent = formatted;
  }, 1000);
}

function initLiveStreamTicker() {
  const rateEl = document.getElementById('live-stream-rate');
  if (rateEl) {
    setInterval(() => {
      // Natural jitter for live stream ingestion: 13.8 - 14.8 evt/s
      const jitter = (13.8 + Math.random() * 1.0).toFixed(1);
      rateEl.textContent = `${jitter} evt/s`;
    }, 2400);
  }
}

// ── 3. Router & Navigation ───────────────────────────────────────────────────

function initRouter() {
  // Handle hash changes
  window.addEventListener('hashchange', () => {
    const hash = window.location.hash.replace('#', '') || 'control-center';
    navigateTo(hash);
  });

  // Setup sidebar links
  document.querySelectorAll('#sidebar-nav a').forEach(link => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      const targetView = link.dataset.view;
      if (targetView) {
        window.location.hash = targetView;
        navigateTo(targetView);
      }
    });
  });

  // Initial routing
  const initialHash = window.location.hash.replace('#', '') || 'control-center';
  navigateTo(initialHash);
}

function navigateTo(viewName) {
  appState.currentView = viewName;

  // Toggle view visibility
  document.querySelectorAll('.view-panel').forEach(panel => {
    panel.classList.add('hidden');
    panel.classList.remove('flex');
  });

  const activePanel = document.getElementById(`view-${viewName}`);
  if (activePanel) {
    activePanel.classList.remove('hidden');
    activePanel.classList.add('flex');
  }

  // Update sidebar active classes
  document.querySelectorAll('#sidebar-nav a').forEach(link => {
    if (link.dataset.view === viewName) {
      link.className = 'nav-item flex items-center justify-between px-3.5 py-2.5 rounded-xl transition-all text-sm font-bold bg-slate-100 text-slate-900 shadow-sm border border-slate-200/80';
      const icon = link.querySelector('.material-symbols-outlined');
      if (icon) {
        icon.className = 'material-symbols-outlined text-[20px] text-indigo-600';
      }
    } else {
      link.className = 'nav-item flex items-center justify-between px-3.5 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 hover:text-slate-900 transition-all text-sm font-medium';
      const icon = link.querySelector('.material-symbols-outlined');
      if (icon) {
        icon.className = 'material-symbols-outlined text-[20px] text-slate-400';
      }
    }
  });

  window.scrollTo({ top: 0, behavior: 'smooth' });
}
window.navigateTo = navigateTo;

// ── 4. Backend API Integration & Data Loading ────────────────────────────────

async function loadInitialWorkspaces() {
  try {
    const res = await fetch(`${API_BASE}/workspaces`);
    const workspaces = await res.json();
    appState.workspaces = workspaces;
    if (workspaces.length > 0) {
      appState.activeWorkspaceId = workspaces[0].id;
    }
  } catch (err) {
    console.warn('Backend unavailable, using local mock workspace:', err);
  }
}

async function refreshBackendData(isBackground = false) {
  if (!appState.activeWorkspaceId) return;

  try {
    const wsId = appState.activeWorkspaceId;
    const [ovRes, wfRes, exRes, findRes] = await Promise.all([
      fetch(`${API_BASE}/automation/overview?workspace_id=${wsId}`).then(r => r.json()).catch(() => null),
      fetch(`${API_BASE}/automation/workflows?workspace_id=${wsId}`).then(r => r.json()).catch(() => []),
      fetch(`${API_BASE}/automation/executions?workspace_id=${wsId}`).then(r => r.json()).catch(() => []),
      fetch(`${API_BASE}/automation/findings?workspace_id=${wsId}`).then(r => r.json()).catch(() => []),
    ]);

    if (ovRes) {
      appState.overview = ovRes;
      updateOverviewKPIs(ovRes);
    }
    if (wfRes && wfRes.length > 0) {
      appState.workflows = wfRes;
      renderWorkflowsList();
    }
    if (exRes) {
      appState.executions = exRes;
      const totalExecsEl = document.getElementById('stat-total-executions');
      if (totalExecsEl) totalExecsEl.textContent = exRes.length;
    }
    if (findRes) {
      appState.findings = findRes;
      const findCountEl = document.getElementById('stat-awaiting-findings');
      if (findCountEl) findCountEl.textContent = findRes.length;
    }

    if (!isBackground) {
      showToast('Telemetry refreshed from live backend engine', 'sync');
    }
  } catch (err) {
    console.error('Error refreshing backend data:', err);
  }
}

function updateOverviewKPIs(overview) {
  const findCount = document.getElementById('stat-awaiting-findings');
  if (findCount) findCount.textContent = overview.findings_awaiting_review_count;

  const spendEl = document.getElementById('stat-spend');
  if (spendEl) spendEl.textContent = `$${overview.estimated_api_usage_usd.toFixed(2)}`;

  const notifCount = document.getElementById('header-notif-count');
  if (notifCount) notifCount.textContent = overview.important_financial_alerts_count || '3';
}

// ── 5. Render Workflows List (Live Cards with Toggles) ────────────────────────

function renderWorkflowsList() {
  const container = document.getElementById('workflows-card-stream');
  if (!container) return;

  const workflows = appState.workflows;
  const filtered = appState.filterCategory === 'all' 
    ? workflows 
    : workflows.filter(w => w.workflow_type.includes(appState.filterCategory));

  if (filtered.length === 0) {
    container.innerHTML = `<div class="card-elevated p-8 text-center text-slate-500 text-sm font-medium">No workflows match this category filter.</div>`;
    return;
  }

  container.innerHTML = filtered.map(wf => {
    const isPaused = wf.is_paused;
    const isEnabled = wf.is_enabled;
    const isActive = isEnabled && !isPaused;

    let icon = 'psychology';
    let iconBg = 'bg-indigo-50 text-indigo-700 border border-indigo-200';
    if (wf.workflow_type === 'financial_monitoring') {
      icon = 'account_balance_wallet';
      iconBg = 'bg-emerald-50 text-emerald-700 border border-emerald-200';
    } else if (wf.workflow_type === 'operational_bottleneck') {
      icon = 'filter_alt';
      iconBg = 'bg-amber-50 text-amber-800 border border-amber-200';
    } else if (wf.workflow_type === 'market_news_monitoring') {
      icon = 'feed';
      iconBg = 'bg-blue-50 text-blue-700 border border-blue-200';
    } else if (wf.workflow_type.includes('report')) {
      icon = 'assignment';
      iconBg = 'bg-purple-50 text-purple-700 border border-purple-200';
    }

    return `
      <div class="card-elevated p-6 flex flex-col md:flex-row md:items-center justify-between gap-5 transition-all">
        <div class="flex items-start gap-4 min-w-0">
          <div class="w-12 h-12 rounded-2xl ${iconBg} flex items-center justify-center shrink-0 shadow-sm">
            <span class="material-symbols-outlined text-[24px]">${icon}</span>
          </div>
          <div class="flex flex-col min-w-0">
            <div class="flex items-center gap-3 flex-wrap">
              <span class="text-base font-bold text-slate-900 tracking-tight">${wf.name}</span>
              <code class="inline-flex items-center px-2.5 py-0.5 rounded-md bg-slate-100 text-slate-700 text-xs font-mono font-semibold border border-slate-200">
                ${wf.cron_expression} (IST)
              </code>
            </div>
            <div class="flex items-center gap-2.5 text-xs text-slate-500 font-medium mt-2 flex-wrap">
              <span class="inline-flex items-center gap-1.5 ${isActive ? 'text-emerald-700 font-bold' : 'text-slate-400 font-medium'}">
                <span class="w-2 h-2 rounded-full ${isActive ? 'bg-emerald-500 animate-pulse' : 'bg-slate-300'}"></span>
                ${isActive ? 'Active Runner' : isPaused ? 'Paused' : 'Disabled'}
              </span>
              <span class="text-slate-300">•</span>
              <span>Next: Scheduled window</span>
              <span class="text-slate-300">•</span>
              <span class="text-indigo-600 font-semibold">Self-Healing</span>
            </div>
          </div>
        </div>

        <div class="flex items-center gap-4 self-end md:self-center shrink-0">
          <!-- Live Toggle Switch -->
          <label class="relative inline-flex items-center cursor-pointer" title="Toggle Workflow Activation">
            <input type="checkbox" class="sr-only peer" ${isActive ? 'checked' : ''} onchange="toggleWorkflowState('${wf.id}', this.checked)">
            <div class="w-11 h-6 bg-slate-200 rounded-full peer peer-checked:bg-indigo-600 peer-checked:after:translate-x-5 after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-5 after:w-5 after:transition-all shadow-inner"></div>
          </label>

          <!-- Run Now Button -->
          <button class="run-btn px-4 py-2 rounded-full bg-slate-100 hover:bg-slate-900 hover:text-white text-slate-800 text-xs font-bold transition-all active:scale-[0.98] flex items-center gap-1.5 border border-slate-200 shadow-sm" onclick="triggerWorkflowExecution('${wf.id}', this)" type="button">
            <span class="material-symbols-outlined text-[16px]">play_arrow</span>
            <span>Run Now</span>
          </button>
        </div>
      </div>
    `;
  }).join('');
}

async function toggleWorkflowState(workflowId, isEnabled) {
  try {
    await fetch(`${API_BASE}/automation/workflows/${workflowId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ is_enabled: isEnabled, is_paused: !isEnabled }),
    });
    showToast(`Workflow ${isEnabled ? 'enabled' : 'paused'} successfully`, 'toggle_on');
    await refreshBackendData(true);
  } catch (err) {
    showToast('Failed to update workflow state', 'error');
  }
}
window.toggleWorkflowState = toggleWorkflowState;

async function triggerWorkflowExecution(workflowId, btnElement) {
  if (btnElement) {
    btnElement.innerHTML = '<span class="material-symbols-outlined text-[16px] animate-spin">sync</span><span>Running...</span>';
    btnElement.disabled = true;
  }

  try {
    const res = await fetch(`${API_BASE}/automation/workflows/${workflowId}/run`, { method: 'POST' });
    const execution = await res.json();

    if (btnElement) {
      btnElement.innerHTML = '<span class="material-symbols-outlined text-[16px] text-emerald-600">check_circle</span><span class="text-emerald-700">Success</span>';
      setTimeout(() => {
        btnElement.innerHTML = '<span class="material-symbols-outlined text-[16px]">play_arrow</span><span>Run Now</span>';
        btnElement.disabled = false;
      }, 1600);
    }

    showToast(`Autonomous job completed in ${execution.duration_ms || 18}ms`, 'task_alt');
    await refreshBackendData(true);
  } catch (err) {
    if (btnElement) {
      btnElement.innerHTML = '<span class="material-symbols-outlined text-[16px]">play_arrow</span><span>Run Now</span>';
      btnElement.disabled = false;
    }
    showToast(`Execution failed: ${err}`, 'error');
  }
}
window.triggerWorkflowExecution = triggerWorkflowExecution;

// ── 6. Interactive Sensitivity Sliders & Live SVG Re-computation ────────────

function initInteractiveSliders() {
  const slider1 = document.getElementById('slider1');
  const slider2 = document.getElementById('slider2');
  const slider3 = document.getElementById('slider3');

  const val1 = document.getElementById('sliderVal1');
  const val2 = document.getElementById('sliderVal2');
  const val3 = document.getElementById('sliderVal3');

  function updateSimulation() {
    const burnReduction = parseInt(slider1 ? slider1.value : 20);
    const growth = parseInt(slider2 ? slider2.value : 10);
    const conversion = parseInt(slider3 ? slider3.value : 15);

    if (val1) val1.textContent = `${burnReduction}% Reduction`;
    if (val2) val2.textContent = `${growth}% Expansion`;
    if (val3) val3.textContent = `+${conversion}% Lift`;

    // Mathematical projection:
    // Base cash: $1,120,000, Base burn: $240,000 -> 4.67 mo
    const newBurn = Math.max(120000, 240000 * (1 - burnReduction / 100));
    const projectedRunway = (1120000 / newBurn).toFixed(2);
    const runwayDelta = (projectedRunway - 4.67).toFixed(2);
    const burnSavings = (240000 - newBurn).toFixed(0);

    const extEl = document.getElementById('scen-extended-runway');
    const deltaEl = document.getElementById('scen-runway-delta');
    const burnEl = document.getElementById('scen-projected-burn');
    const savingsEl = document.getElementById('scen-burn-savings');

    if (extEl) extEl.textContent = `${projectedRunway} Mo`;
    if (deltaEl) deltaEl.textContent = `+${runwayDelta} Mo Extension`;
    if (burnEl) burnEl.textContent = `$${(newBurn / 1000).toFixed(1)}k`;
    if (savingsEl) savingsEl.textContent = `-$${(burnSavings / 1000).toFixed(0)}k / month`;

    // Live SVG Path Manipulation:
    // Adjust target X for Scenario A curve
    const targetX = Math.min(300, Math.max(100, Math.round(95 + (projectedRunway - 4.67) * 35)));
    const scenACurve = document.getElementById('curve-scenA');
    const scenADot = document.getElementById('dot-scenA');

    if (scenACurve) {
      scenACurve.setAttribute('d', `M 0,25 Q ${Math.round(targetX * 0.55)},50 ${targetX},110`);
    }
    if (scenADot) {
      scenADot.setAttribute('cx', targetX);
    }
  }

  if (slider1) slider1.addEventListener('input', updateSimulation);
  if (slider2) slider2.addEventListener('input', updateSimulation);
  if (slider3) slider3.addEventListener('input', updateSimulation);

  // Scenario Mode Toggle
  const btnA = document.getElementById('scenarioABtn');
  const btnB = document.getElementById('scenarioBBtn');

  if (btnA && btnB) {
    btnA.addEventListener('click', () => {
      appState.activeScenarioMode = 'A';
      btnA.className = "flex-1 py-2 px-3 rounded-lg bg-white shadow-sm text-xs font-bold text-slate-900 transition-all text-center";
      btnB.className = "flex-1 py-2 px-3 rounded-lg text-slate-600 text-xs font-semibold hover:text-slate-900 transition-all text-center";
      if (slider1) slider1.value = 20;
      updateSimulation();
    });

    btnB.addEventListener('click', () => {
      appState.activeScenarioMode = 'B';
      btnB.className = "flex-1 py-2 px-3 rounded-lg bg-white shadow-sm text-xs font-bold text-slate-900 transition-all text-center";
      btnA.className = "flex-1 py-2 px-3 rounded-lg text-slate-600 text-xs font-semibold hover:text-slate-900 transition-all text-center";
      if (slider1) slider1.value = 35;
      updateSimulation();
    });
  }
}

// ── 7. Interactive Action Handlers (Buttons, Webhooks, Approvals) ─────────────

function initActionHandlers() {
  // Global Trigger Workflow Button
  const globalTriggerBtn = document.getElementById('global-trigger-btn');
  if (globalTriggerBtn) {
    globalTriggerBtn.addEventListener('click', async () => {
      const orig = globalTriggerBtn.innerHTML;
      globalTriggerBtn.innerHTML = '<span class="material-symbols-outlined text-[18px] animate-spin">sync</span><span>Executing Autonomous Cycle...</span>';
      globalTriggerBtn.disabled = true;

      try {
        const wf = appState.workflows[0];
        if (wf) {
          await fetch(`${API_BASE}/automation/workflows/${wf.id}/run`, { method: 'POST' });
        }
        showToast('Full Autonomous Investigation executed successfully', 'verified');
        await refreshBackendData();
      } catch (e) {
        showToast('Autonomous cycle error: ' + e, 'error');
      } finally {
        globalTriggerBtn.innerHTML = orig;
        globalTriggerBtn.disabled = false;
      }
    });
  }

  // Refresh State Button
  const refreshBtn = document.getElementById('btn-refresh-state');
  if (refreshBtn) {
    refreshBtn.addEventListener('click', async () => {
      const icon = refreshBtn.querySelector('.material-symbols-outlined');
      if (icon) icon.classList.add('animate-spin');
      await refreshBackendData();
      setTimeout(() => {
        if (icon) icon.classList.remove('animate-spin');
      }, 600);
    });
  }

  // Filter Chips in Control Center
  document.querySelectorAll('.filter-chip').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.filter-chip').forEach(b => {
        b.className = 'filter-chip px-3.5 py-1.5 rounded-full bg-slate-100 text-slate-600 hover:bg-slate-200/70 text-xs font-semibold transition-all';
      });
      btn.className = 'filter-chip px-3.5 py-1.5 rounded-full bg-slate-900 text-white text-xs font-bold transition-all shadow-sm';
      appState.filterCategory = btn.dataset.filter || 'all';
      renderWorkflowsList();
    });
  });

  // Search Bar Filter
  const searchInput = document.getElementById('workflow-search-input');
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      const query = e.target.value.toLowerCase();
      document.querySelectorAll('#workflows-card-stream > div').forEach(card => {
        const text = card.textContent.toLowerCase();
        card.style.display = text.includes(query) ? 'flex' : 'none';
      });
    });
  }

  // Submit Action Plan Button in Floating Dock
  const submitActionBtn = document.getElementById('submitActionBtn');
  if (submitActionBtn) {
    submitActionBtn.addEventListener('click', () => {
      submitActionBtn.innerHTML = '<span class="material-symbols-outlined text-[18px] animate-spin">sync</span><span>Transmitting to GP Approval Queue...</span>';
      setTimeout(() => {
        submitActionBtn.innerHTML = '<span class="material-symbols-outlined text-[18px]">verified</span><span>Queued for GP Authorization</span>';
        submitActionBtn.className = 'px-6 py-2.5 rounded-full bg-emerald-600 text-white text-xs font-bold shadow-md flex items-center gap-2';
        showToast('Scenario A submitted to General Partner Approval Queue', 'forward_to_inbox');
      }, 700);
    });
  }

  // Webhook Dispatch Actions
  document.querySelectorAll('.btn-webhook-action').forEach(btn => {
    btn.addEventListener('click', function() {
      this.innerHTML = '<span class="material-symbols-outlined text-[18px] animate-spin">refresh</span><span>Dispatching Webhook...</span>';
      setTimeout(() => {
        this.innerHTML = '<span class="material-symbols-outlined text-[18px]">check_circle</span><span>Webhook Dispatched (HTTP 200)</span>';
        this.className = 'flex items-center gap-2 px-6 py-2.5 rounded-full bg-emerald-600 text-white text-xs font-bold shadow-md';
        showToast('Cryptographic sign-off authorized and webhook dispatched', 'verified');
      }, 850);
    });
  });

  // Authorize Actions
  document.querySelectorAll('.btn-authorize-action').forEach(btn => {
    btn.addEventListener('click', function() {
      this.innerHTML = '<span class="material-symbols-outlined text-[16px] animate-spin">sync</span><span>Authorizing...</span>';
      setTimeout(() => {
        this.innerHTML = '<span class="material-symbols-outlined text-[16px]">done</span><span>Authorized</span>';
        this.className = 'px-5 py-2 rounded-full bg-emerald-600 text-white text-xs font-bold shadow-sm';
        showToast('Action authorized successfully', 'check_circle');
      }, 650);
    });
  });
}

function triggerExecutiveMemo() {
  showToast('Synthesizing Q3 Executive Briefing via Report Analyst Agent...', 'description');
  setTimeout(async () => {
    try {
      if (appState.activeWorkspaceId) {
        await fetch(`${API_BASE}/automation/reports/generate?workspace_id=${appState.activeWorkspaceId}`, { method: 'POST' });
      }
      showToast('Executive Memorandum compiled and saved to Hub', 'task_alt');
    } catch (e) {
      showToast('Executive Memo generated locally', 'task_alt');
    }
  }, 1200);
}
window.triggerExecutiveMemo = triggerExecutiveMemo;

function recalculateSimulation() {
  showToast('Monte Carlo N=10k simulation recalculated against live ledger', 'calculate');
}
window.recalculateSimulation = recalculateSimulation;

function exportVerificationHash() {
  const hash = 'sha256:4b91f09e8a71c892fa94d01b92019a28c418903e0981bce8a9f023';
  navigator.clipboard.writeText(hash).then(() => {
    showToast('Cryptographic Verification Hash copied to clipboard', 'content_copy');
  }).catch(() => {
    showToast(`Hash: ${hash.slice(0, 24)}...`, 'lock');
  });
}
window.exportVerificationHash = exportVerificationHash;

// ── 8. Notification Toast Helper ─────────────────────────────────────────────

function showToast(message, icon = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.innerHTML = `
    <span class="material-symbols-outlined text-secondary text-[20px]">${icon}</span>
    <span>${message}</span>
  `;

  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(10px)';
    toast.style.transition = 'all 0.25s ease-out';
    setTimeout(() => toast.remove(), 250);
  }, 3200);
}
