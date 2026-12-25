// DraftForge Main Application Controller (Dual-Mode: Live Local GRID API + Static GitHub Pages Demo).
import { CHAMPION_META, initDDragon, champIconUrl, champFallbackSvg, champMeta } from "./js/ddragon.js";
import { SYNTHETIC_TEAMS, SYNTHETIC_REPORTS, SYNTHETIC_SERIES_REPLAY } from "./js/synthetic-data.js";
import {
  PRO_DRAFT_SEQUENCE,
  createSeriesState,
  getFearlessLockedForGame,
  getUnavailableMap,
  applyDraftStep,
  undoDraftStep,
  computeCompProfile,
  buildPoolLookup,
  recommendLocal,
} from "./js/draft-engine.js";
import { renderScoutingTab, renderSeriesReplay } from "./js/macro-view.js";

const state = {
  liveGridMode: false,
  teams: [],
  blueTeamId: "",
  redTeamId: "",
  blueReport: null,
  redReport: null,
  scoutFocus: "red",
  series: createSeriesState("Bo5"),
  roleFilter: "ALL",
  searchQuery: "",
  currentReplay: null,
  currentReplayGameIdx: 0,
  lastRecs: [],
};

async function fetchJson(url, opts) {
  const res = await fetch(url, opts);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function detectDataSource() {
  const pill = document.getElementById("mode-pill");
  try {
    const status = await fetchJson("/api/status");
    if (status.ok && status.mode === "LIVE_GRID_LOCAL" && status.teamsCount > 0) {
      state.liveGridMode = true;
      const tRes = await fetchJson("/api/teams");
      state.teams = tRes.teams || [];
      pill.className = "mode-pill mode-live";
      pill.textContent = `LIVE LOCAL GRID · ${status.teamsCount} LoL Teams · ${status.seriesCount} Series (${status.localFeedsCount} .zst mounted)`;
      document.getElementById("replay-badge").textContent = `${status.localFeedsCount} .zst LIVE`;
      return;
    }
  } catch (_) {
    // Expected when opened on static GitHub Pages
  }
  state.liveGridMode = false;
  state.teams = SYNTHETIC_TEAMS;
  pill.className = "mode-pill mode-demo";
  pill.textContent = "STATIC DEMO MODE · Synthetic Scenarios (Zero GRID Data)";
  document.getElementById("replay-badge").textContent = "DEMO Bo5";
}

async function loadTeamReport(teamId) {
  if (state.liveGridMode) {
    const res = await fetchJson(`/api/scout?team_id=${encodeURIComponent(teamId)}`);
    return res.report;
  }
  return SYNTHETIC_REPORTS[teamId] || SYNTHETIC_REPORTS[SYNTHETIC_TEAMS[0].id];
}

function populateTeamSelectors() {
  const blueSel = document.getElementById("blue-team-select");
  const redSel = document.getElementById("red-team-select");
  const opts = state.teams
    .map((t) => `<option value="${t.id}">${t.name} (${t.winRate}% · ${t.games}g)</option>`)
    .join("");
  blueSel.innerHTML = opts;
  redSel.innerHTML = opts;

  // Prefer Cloud9 Kia on Blue if present in live GRID data
  const c9 = state.teams.find((t) => t.name.toLowerCase().includes("cloud9"));
  state.blueTeamId = c9 ? c9.id : state.teams[0].id;
  const opp = state.teams.find((t) => t.id !== state.blueTeamId) || state.teams[0];
  state.redTeamId = opp.id;

  blueSel.value = state.blueTeamId;
  redSel.value = state.redTeamId;
}

async function refreshTeamReports() {
  [state.blueReport, state.redReport] = await Promise.all([
    loadTeamReport(state.blueTeamId),
    loadTeamReport(state.redTeamId),
  ]);
  renderAll();
}

function renderGameTabs() {
  const wrap = document.getElementById("game-tabs");
  wrap.innerHTML = state.series.games
    .map((g, idx) => {
      const done = g.history.length >= PRO_DRAFT_SEQUENCE.length || g.locked;
      return `<button class="game-tab ${idx === state.series.currentGameIdx ? "active" : ""} ${done ? "done" : ""}" data-idx="${idx}">Game ${g.gameNumber}${done ? " ✓" : ""}</button>`;
    })
    .join("");
  wrap.querySelectorAll(".game-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.series.currentGameIdx = Number(btn.dataset.idx);
      renderDraftBoard();
    });
  });
}

function renderFearlessStrip() {
  const locked = getFearlessLockedForGame(state.series, state.series.currentGameIdx);
  document.getElementById("fearless-count").textContent = String(locked.length);
  const el = document.getElementById("fearless-chips");
  if (!locked.length) {
    el.innerHTML = `<span class="muted small">Game ${state.series.currentGameIdx + 1} active — no prior Fearless locks yet. Draft picks or click "Lock Game &amp; Next" to activate cross-game lockouts.</span>`;
    return;
  }
  el.innerHTML = locked
    .map(
      (it) => `
      <span class="fearless-chip">
        <img src="${champIconUrl(it.champion)}" onerror="this.src='${champFallbackSvg(it.champion)}'" alt="${it.champion}" />
        ${it.champion} <span class="g-tag">G${it.game} ${it.pickedBy === "blue" ? "B" : "R"}</span>
      </span>`
    )
    .join("");
}

function renderSidePanel(side, report, bans, picks, activeStep) {
  document.getElementById(`${side}-team-name`).textContent = report ? report.team.name : side.toUpperCase();
  const sideStats = report ? (side === "blue" ? report.team.blueSide : report.team.redSide) : null;
  document.getElementById(`${side}-wr-badge`).textContent = sideStats
    ? `${side.toUpperCase()} ${sideStats.winRate}% (${sideStats.games}g)`
    : "—";

  const bansEl = document.getElementById(`${side}-bans`);
  bansEl.innerHTML = Array.from({ length: 5 }, (_, i) => {
    const ch = bans[i];
    const isNext = activeStep && activeStep.side === side && activeStep.action === "ban" && i === bans.length;
    return `<div class="ban-slot ${ch ? "filled" : ""} ${isNext ? "active-slot" : ""}" title="${ch || `${side.toUpperCase()} Ban ${i + 1}`}">
      ${ch ? `<img src="${champIconUrl(ch)}" onerror="this.src='${champFallbackSvg(ch)}'" alt="${ch}" />` : `B${i + 1}`}
    </div>`;
  }).join("");

  const picksEl = document.getElementById(`${side}-picks`);
  picksEl.innerHTML = Array.from({ length: 5 }, (_, i) => {
    const ch = picks[i];
    const isNext = activeStep && activeStep.side === side && activeStep.action === "pick" && i === picks.length;
    const meta = ch ? champMeta(ch) : null;
    return `<div class="pick-slot ${isNext ? "active-slot" : ""}">
      <div class="pick-avatar">
        ${ch ? `<img src="${champIconUrl(ch)}" onerror="this.src='${champFallbackSvg(ch)}'" alt="${ch}" />` : `P${i + 1}`}
      </div>
      <div class="pick-info">
        <div class="pick-name">${ch || (isNext ? "Selecting now..." : `Pick Slot ${i + 1}`)}</div>
        <div class="pick-meta">${meta ? `<span>${meta.role}</span><span>·</span><span>${meta.dmg}</span><span>·</span><span>${meta.tags.slice(0, 2).join(", ")}</span>` : "<span>Awaiting pick</span>"}</div>
      </div>
    </div>`;
  }).join("");

  const compEl = document.getElementById(`${side}-comp-bars`);
  compEl.innerHTML = computeCompProfile(picks)
    .map(
      (row) => `
      <div class="comp-row">
        <span class="muted">${row.label}</span>
        <div class="bar-track"><div class="bar-fill" style="width:${row.pct}%"></div></div>
        <span style="text-align:right;font-weight:700">${row.val}</span>
      </div>`
    )
    .join("");
}

function renderExhaustionRadar() {
  const unavailable = getUnavailableMap(state.series, state.series.currentGameIdx);
  const renderTeamBox = (report, sideLabel, colorVar) => {
    if (!report) return "";
    const rows = (report.players || []).slice(0, 5).map((p) => {
      const top = p.topPool || [];
      const remaining = top.filter((c) => !unavailable.has(c.champion));
      const ratio = top.length ? Math.round((remaining.length / top.length) * 100) : 100;
      const liveRisk = remaining.length <= 2 ? "HIGH" : remaining.length <= 3 ? "MEDIUM" : "LOW";
      return `
        <div class="ex-player-row">
          <strong>${p.name}</strong>
          <div>
            <div class="bar-track"><div class="bar-fill" style="width:${ratio}%;background:${liveRisk === "HIGH" ? "var(--red)" : liveRisk === "MEDIUM" ? "var(--amber)" : "var(--emerald)"}"></div></div>
            <div class="muted" style="font-size:10px;margin-top:2px">${remaining.length}/${top.length} comfort left: ${remaining.slice(0, 3).map((x) => x.champion).join(", ") || "DEPLETED!"}</div>
          </div>
          <span class="risk-badge risk-${liveRisk}">${liveRisk}</span>
        </div>
      `;
    }).join("");
    return `<div class="ex-team">
      <div class="ex-team-title"><span style="color:${colorVar}">${sideLabel} · ${report.team.name}</span><span class="muted small">Game ${state.series.currentGameIdx + 1} Pool Depth</span></div>
      ${rows}
    </div>`;
  };

  document.getElementById("exhaustion-grid").innerHTML =
    renderTeamBox(state.blueReport, "BLUE", "var(--c9)") +
    renderTeamBox(state.redReport, "RED", "var(--red)");
}

async function renderRecommendations() {
  const g = state.series.games[state.series.currentGameIdx];
  const stepIdx = g.history.length;
  const recsEl = document.getElementById("coach-recs");
  const subEl = document.getElementById("coach-subtitle");
  const srcTag = document.getElementById("coach-source-tag");

  if (stepIdx >= PRO_DRAFT_SEQUENCE.length) {
    state.lastRecs = [];
    subEl.textContent = `Game ${g.gameNumber} draft complete! Click "Lock Game & Next" to carry all 10 picks into the Fearless lockout pool.`;
    recsEl.innerHTML = `<div class="muted small" style="grid-column:1/-1;padding:6px 0">All 20 ban/pick slots filled for Game ${g.gameNumber}.</div>`;
    return;
  }

  const step = PRO_DRAFT_SEQUENCE[stepIdx];
  let result = recommendLocal(state.series, state.blueReport, state.redReport);
  srcTag.textContent = "Client Engine";

  if (state.liveGridMode) {
    try {
      const fearlessLocked = getFearlessLockedForGame(state.series, state.series.currentGameIdx).map((x) => x.champion);
      const apiRes = await fetchJson("/api/recommend-draft", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          stepIndex: stepIdx,
          fearlessLocked,
          bans: [...g.blueBans, ...g.redBans],
          bluePicks: g.bluePicks,
          redPicks: g.redPicks,
          allyPool: buildPoolLookup(step.side === "blue" ? state.blueReport : state.redReport),
          oppPool: buildPoolLookup(step.side === "blue" ? state.redReport : state.blueReport),
        }),
      });
      if (apiRes.ok && apiRes.result) {
        result = apiRes.result;
        srcTag.textContent = "Python GRID Engine";
      }
    } catch (_) {
      // keep local result
    }
  }

  state.lastRecs = result.recommendations || [];
  subEl.textContent = `Top suggestions for ${step.side.toUpperCase()} ${step.action.toUpperCase()} (${step.slot}) — click any card to draft immediately`;
  recsEl.innerHTML = state.lastRecs.slice(0, 6).map((r) => `
    <button class="rec-card" data-champ="${r.champion}">
      <img src="${champIconUrl(r.champion)}" onerror="this.src='${champFallbackSvg(r.champion)}'" alt="${r.champion}" />
      <div style="min-width:0;flex:1">
        <div class="rec-title"><span>${r.champion}</span><span class="rec-score">${r.score}</span></div>
        <div class="rec-reason">${(r.reasons || []).join(" · ")}</div>
      </div>
    </button>
  `).join("");

  recsEl.querySelectorAll(".rec-card").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (applyDraftStep(state.series, btn.dataset.champ)) renderDraftBoard();
    });
  });
}

function renderChampionGrid() {
  const unavailable = getUnavailableMap(state.series, state.series.currentGameIdx);
  const allChamps = new Set(Object.keys(CHAMPION_META));
  for (const rep of [state.blueReport, state.redReport]) {
    for (const c of rep?.topChampions || []) allChamps.add(c.champion);
  }
  const q = state.searchQuery.trim().toLowerCase();
  const list = [...allChamps]
    .filter((name) => {
      const m = champMeta(name);
      if (state.roleFilter !== "ALL" && m.role !== state.roleFilter) return false;
      if (q && !name.toLowerCase().includes(q)) return false;
      return true;
    })
    .sort((a, b) => a.localeCompare(b));

  const gridEl = document.getElementById("champ-grid");
  gridEl.innerHTML = list
    .map((name) => {
      const m = champMeta(name);
      const unav = unavailable.get(name);
      const badge = unav
        ? `<span class="${unav.reason === "FEARLESS" ? "lock-tag" : "used-tag"}">${unav.label}</span>`
        : "";
      return `
        <button class="champ-tile" data-champ="${name}" ${unav ? "disabled" : ""}>
          ${badge}
          <img src="${champIconUrl(name)}" onerror="this.src='${champFallbackSvg(name)}'" alt="${name}" loading="lazy" />
          <div class="c-name">${name}</div>
          <div class="c-role">${m.role} · ${m.dmg}</div>
        </button>`;
    })
    .join("");

  gridEl.querySelectorAll(".champ-tile:not(:disabled)").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (applyDraftStep(state.series, btn.dataset.champ)) renderDraftBoard();
    });
  });
}

function renderDraftBoard() {
  renderGameTabs();
  renderFearlessStrip();
  const g = state.series.games[state.series.currentGameIdx];
  const step = g.history.length < PRO_DRAFT_SEQUENCE.length ? PRO_DRAFT_SEQUENCE[g.history.length] : null;
  const banner = document.getElementById("turn-banner");
  if (!step) {
    banner.className = "turn-banner turn-done";
    banner.textContent = `GAME ${g.gameNumber} COMPLETE (20/20)`;
  } else {
    banner.className = `turn-banner ${step.side === "blue" ? "turn-blue" : "turn-red"}`;
    banner.textContent = `STEP ${g.history.length + 1}/20 · ${step.side.toUpperCase()} ${step.action.toUpperCase()} (${step.slot})`;
  }

  renderSidePanel("blue", state.blueReport, g.blueBans, g.bluePicks, step);
  renderSidePanel("red", state.redReport, g.redBans, g.redPicks, step);
  renderChampionGrid();
  renderExhaustionRadar();
  renderRecommendations();
}

function renderScout() {
  const rep = state.scoutFocus === "red" ? state.redReport : state.blueReport;
  if (!rep) return;
  renderScoutingTab(rep, openSeriesReplay);
}

async function openSeriesReplay(seriesId) {
  switchTab("replay");
  const wrap = document.getElementById("replay-container");
  wrap.innerHTML = `<div class="card empty-card"><h3>Streaming GRID series ${seriesId}...</h3><p class="muted">Decompressing .jsonl.zst on-demand via Python 3.14 zstd.</p></div>`;
  try {
    if (state.liveGridMode) {
      const res = await fetchJson(`/api/series/${encodeURIComponent(seriesId)}/macro`);
      state.currentReplay = res.series;
    } else {
      state.currentReplay = SYNTHETIC_SERIES_REPLAY;
    }
    state.currentReplayGameIdx = 0;
    renderSeriesReplay(state.currentReplay, 0, selectReplayGame);
  } catch (err) {
    wrap.innerHTML = `<div class="card empty-card"><h3>Unable to stream series ${seriesId}</h3><p class="muted">${err.message}</p></div>`;
  }
}

function selectReplayGame(gIdx) {
  state.currentReplayGameIdx = gIdx;
  if (state.currentReplay) {
    renderSeriesReplay(state.currentReplay, gIdx, selectReplayGame);
  }
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((b) => {
    const active = b.dataset.tab === tabName;
    b.classList.toggle("active", active);
    b.setAttribute("aria-selected", String(active));
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `tab-${tabName}`);
  });
}

function renderAll() {
  renderDraftBoard();
  renderScout();
}

function bindEvents() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  document.getElementById("blue-team-select").addEventListener("change", (e) => {
    state.blueTeamId = e.target.value;
    refreshTeamReports();
  });
  document.getElementById("red-team-select").addEventListener("change", (e) => {
    state.redTeamId = e.target.value;
    refreshTeamReports();
  });
  document.getElementById("btn-swap-sides").addEventListener("click", () => {
    [state.blueTeamId, state.redTeamId] = [state.redTeamId, state.blueTeamId];
    document.getElementById("blue-team-select").value = state.blueTeamId;
    document.getElementById("red-team-select").value = state.redTeamId;
    refreshTeamReports();
  });

  document.getElementById("fmt-bo3").addEventListener("click", () => {
    document.getElementById("fmt-bo3").classList.add("active");
    document.getElementById("fmt-bo5").classList.remove("active");
    state.series = createSeriesState("Bo3");
    renderDraftBoard();
  });
  document.getElementById("fmt-bo5").addEventListener("click", () => {
    document.getElementById("fmt-bo5").classList.add("active");
    document.getElementById("fmt-bo3").classList.remove("active");
    state.series = createSeriesState("Bo5");
    renderDraftBoard();
  });

  document.getElementById("btn-autopick").addEventListener("click", () => {
    const top = state.lastRecs[0];
    if (top && applyDraftStep(state.series, top.champion)) renderDraftBoard();
  });
  document.getElementById("btn-undo").addEventListener("click", () => {
    if (undoDraftStep(state.series)) renderDraftBoard();
  });
  document.getElementById("btn-lock-next").addEventListener("click", () => {
    const cur = state.series.games[state.series.currentGameIdx];
    cur.locked = true;
    if (state.series.currentGameIdx + 1 < state.series.maxGames) {
      state.series.currentGameIdx += 1;
    }
    renderDraftBoard();
  });
  document.getElementById("btn-reset-series").addEventListener("click", () => {
    state.series = createSeriesState(state.series.format);
    renderDraftBoard();
  });

  document.getElementById("champ-search").addEventListener("input", (e) => {
    state.searchQuery = e.target.value;
    renderChampionGrid();
  });
  document.querySelectorAll("#role-filters .role-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#role-filters .role-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.roleFilter = btn.dataset.role;
      renderChampionGrid();
    });
  });

  document.getElementById("scout-focus-red").addEventListener("click", () => {
    state.scoutFocus = "red";
    document.getElementById("scout-focus-red").classList.add("active");
    document.getElementById("scout-focus-blue").classList.remove("active");
    renderScout();
  });
  document.getElementById("scout-focus-blue").addEventListener("click", () => {
    state.scoutFocus = "blue";
    document.getElementById("scout-focus-blue").classList.add("active");
    document.getElementById("scout-focus-red").classList.remove("active");
    renderScout();
  });

  document.getElementById("btn-load-featured-replay").addEventListener("click", () => {
    const rep = state.blueReport || state.redReport;
    const localSeries = rep?.recentSeries?.find((s) => s.hasLocalFeed);
    openSeriesReplay(localSeries ? localSeries.seriesId : "syn-bo5-01");
  });

  document.getElementById("btn-export-json").addEventListener("click", () => {
    const payload = {
      exportedAt: new Date().toISOString(),
      tool: "DraftForge (Cloud9 x JetBrains Sky's The Limit 2026)",
      blueTeam: state.blueReport?.team?.name,
      redTeam: state.redReport?.team?.name,
      series: state.series,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `draftforge_${state.series.format.toLowerCase()}_plan.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  });

  document.getElementById("btn-print-brief").addEventListener("click", () => window.print());
}

async function boot() {
  bindEvents();
  await Promise.all([initDDragon(), detectDataSource()]);
  populateTeamSelectors();
  await refreshTeamReports();
}

boot();
