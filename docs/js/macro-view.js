// Rendering helpers for Tab 2 (Opponent Macro Scouting) and Tab 3 (Series Macro Replay).
import { champIconUrl, champFallbackSvg } from "./ddragon.js";

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function fmtDuration(sec) {
  const s = Math.max(0, Number(sec) || 0);
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${m}:${String(r).padStart(2, "0")}`;
}

export function renderScoutingTab(report, onOpenSeries) {
  const t = report.team;
  document.getElementById("scout-team-meta").textContent =
    `${t.name} · ${t.games} valid LoL games · Source: ${report.sourceMode === "LIVE_GRID_LOCAL" ? "Live Local GRID" : "Illustrative Synthetic Demo"}`;

  document.getElementById("scout-kpis").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Overall Win Rate</div>
      <div class="kpi-val" style="color:var(--c9)">${t.winRate}%</div>
      <div class="kpi-sub">${t.wins}W – ${t.games - t.wins}L across ${t.games} games</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Blue Side Win Rate</div>
      <div class="kpi-val" style="color:#38bdf8">${t.blueSide.winRate}%</div>
      <div class="kpi-sub">${t.blueSide.wins}W / ${t.blueSide.games}G on Blue</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Red Side Win Rate</div>
      <div class="kpi-val" style="color:#fb7185">${t.redSide.winRate}%</div>
      <div class="kpi-sub">${t.redSide.wins}W / ${t.redSide.games}G on Red</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Games 3–5 Fearless WR</div>
      <div class="kpi-val" style="color:${t.lateSeries.winRate >= 50 ? "#34d399" : "#fbbf24"}">${t.lateSeries.winRate}%</div>
      <div class="kpi-sub">${t.lateSeries.wins}W / ${t.lateSeries.games} deep-series games</div>
    </div>
  `;

  const briefEl = document.getElementById("coach-brief-list");
  briefEl.innerHTML = (report.coachBrief || []).length
    ? report.coachBrief.map((b) => `<li>${esc(b)}</li>`).join("")
    : `<li class="muted">Play more sample games to generate side/pool anti-strat signals.</li>`;

  const maxPicks = Math.max(1, ...(report.topChampions || []).map((c) => c.picks));
  const chartEl = document.getElementById("priority-chart");
  chartEl.innerHTML = (report.topChampions || []).slice(0, 10).map((c) => {
    const bluePct = Math.round((c.bluePicks / maxPicks) * 100);
    const redPct = Math.round((c.redPicks / maxPicks) * 100);
    return `
      <div class="prio-row">
        <div class="prio-champ">
          <img src="${champIconUrl(c.champion)}" onerror="this.src='${champFallbackSvg(c.champion)}'" alt="${esc(c.champion)}" />
          <span>${esc(c.champion)}</span>
        </div>
        <div class="dual-bar" title="Blue: ${c.bluePicks} | Red: ${c.redPicks}">
          <div class="dual-blue" style="width:${bluePct}%"></div>
          <div class="dual-red" style="width:${redPct}%"></div>
        </div>
        <div class="small muted">${c.picks}g · <strong style="color:${c.winRate >= 55 ? "#34d399" : "var(--text)"}">${c.winRate}%</strong></div>
      </div>
    `;
  }).join("");

  const poolsEl = document.getElementById("player-pools-table");
  poolsEl.innerHTML = (report.players || []).map((p) => `
    <div class="player-card">
      <div class="player-card-head">
        <div>
          <strong>${esc(p.name)}</strong>
          <span class="muted small"> · ${p.games}g · ${p.uniqueChampions} unique · ${p.comfortPoolCount} comfort</span>
        </div>
        <span class="risk-badge risk-${esc(p.fearlessExhaustionRisk)}">FEARLESS: ${esc(p.fearlessExhaustionRisk)}</span>
      </div>
      <div class="pool-pills">
        ${(p.topPool || []).map((cp) => `
          <span class="pool-pill">
            <img src="${champIconUrl(cp.champion)}" onerror="this.src='${champFallbackSvg(cp.champion)}'" alt="${esc(cp.champion)}" />
            ${esc(cp.champion)} <span class="muted">${cp.games}g (${cp.winRate}%)</span>
          </span>
        `).join("")}
      </div>
    </div>
  `).join("");

  const seriesEl = document.getElementById("series-list");
  const rows = (report.recentSeries || []).map((s) => `
    <tr>
      <td><strong>${esc(s.seriesId)}</strong></td>
      <td>${esc(s.event)} <span class="muted small">(${esc(s.stage)})</span></td>
      <td>vs <strong>${esc(s.opponent)}</strong></td>
      <td><strong>${esc(s.score)}</strong> <span class="muted small">(${s.gamesPlayed}g)</span></td>
      <td class="muted small">${esc((s.scheduledStart || "").slice(0, 10))}</td>
      <td>
        ${s.hasLocalFeed
          ? `<button class="btn btn-primary btn-stream-series" data-sid="${esc(s.seriesId)}">Stream Macro Replay →</button>`
          : `<span class="muted small">Mount full STL_DATA_DIR to stream .zst</span>`}
      </td>
    </tr>
  `).join("");

  seriesEl.innerHTML = `
    <table>
      <thead>
        <tr><th>Series ID</th><th>Event / Stage</th><th>Opponent</th><th>Score</th><th>Date</th><th>GRID Feed</th></tr>
      </thead>
      <tbody>${rows || `<tr><td colspan="6" class="muted">No series indexed.</td></tr>`}</tbody>
    </table>
  `;

  seriesEl.querySelectorAll(".btn-stream-series").forEach((btn) => {
    btn.addEventListener("click", () => onOpenSeries(btn.dataset.sid));
  });
}

export function renderSeriesReplay(series, activeGameIdx = 0, onSelectGame) {
  const wrap = document.getElementById("replay-container");
  const games = series.games || [];
  if (!games.length) {
    wrap.innerHTML = `<div class="card">No games found in this series.</div>`;
    return;
  }
  const idx = Math.min(Math.max(0, activeGameIdx), games.length - 1);
  const g = games[idx];
  const blue = g.teams.find((t) => t.side === "blue") || g.teams[0];
  const red = g.teams.find((t) => t.side === "red") || g.teams[1];

  const statsRows = [
    ["Kills", blue.kills, red.kills],
    ["Net Worth", `${(blue.netWorth / 1000).toFixed(1)}k`, `${(red.netWorth / 1000).toFixed(1)}k`, blue.netWorth, red.netWorth],
    ["Towers", blue.towers, red.towers],
    ["Plates", blue.plates, red.plates],
    ["Dragons", blue.dragons, red.dragons],
    ["Voidgrubs", blue.voidGrubs, red.voidGrubs],
    ["Heralds", blue.heralds, red.heralds],
    ["Barons", blue.barons, red.barons],
    ["Vision / m", blue.vspm, red.vspm],
  ];

  const compareHtml = statsRows.map(([lbl, bDisp, rDisp, bNum, rNum]) => {
    const bv = Number(bNum ?? bDisp) || 0;
    const rv = Number(rNum ?? rDisp) || 0;
    const tot = Math.max(1, bv + rv);
    return `
      <div class="stat-compare-row">
        <div class="stat-blue">${bDisp}</div>
        <div class="bar-track" style="direction:rtl"><div class="bar-fill" style="width:${Math.round((bv / tot) * 100)}%"></div></div>
        <div class="stat-label">${lbl}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.round((rv / tot) * 100)}%;background:var(--red)"></div></div>
        <div class="stat-red">${rDisp}</div>
      </div>
    `;
  }).join("");

  const renderRosterTable = (team, accent) => {
    const firstBadges = [
      team.firstBlood ? "🩸 First Blood" : "",
      team.firstDragon ? "🐉 First Dragon" : "",
      team.firstTower ? "🏰 First Tower" : "",
    ].filter(Boolean).join(" · ");
    return `
    <div class="card">
      <div class="panel-head">
        <div>
          <span class="side-tag" style="color:${accent}">${team.side.toUpperCase()} SIDE ${team.won ? "· WINNER" : ""}</span>
          <h3>${esc(team.name)}</h3>
        </div>
        <div class="small muted">${firstBadges}</div>
      </div>
      <table>
        <thead><tr><th>Player</th><th>Champion</th><th>K/D/A</th><th>Total DPM</th><th>Vis/m</th><th>Gold</th></tr></thead>
        <tbody>
          ${(team.players || []).map((p) => `
            <tr>
              <td><strong>${esc(p.name)}</strong></td>
              <td>
                <span class="prio-champ">
                  <img src="${champIconUrl(p.champion)}" onerror="this.src='${champFallbackSvg(p.champion)}'" alt="${esc(p.champion)}" />
                  ${esc(p.champion)}
                </span>
              </td>
              <td><strong>${p.kills}/${p.deaths}/${p.assists}</strong></td>
              <td>${p.dpm}</td>
              <td>${p.vspm}</td>
              <td>${(p.netWorth / 1000).toFixed(1)}k</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </div>
  `;
  };

  wrap.innerHTML = `
    <div class="card">
      <div class="panel-head" style="flex-wrap:wrap">
        <div>
          <h2 style="margin:0 0 4px">${esc(series.teamsLabel)} <span class="pill-mini">Series ${esc(series.seriesId)}</span></h2>
          <div class="muted small">${esc(series.event)} · ${esc(series.stage)} · Streamed ${Number(series.envelopesStreamed || 0).toLocaleString()} GRID envelopes · ${series.fearlessTotalLockedAfterSeries} total Fearless picks</div>
        </div>
        <div class="game-tabs" id="replay-game-tabs">
          ${games.map((gm, i) => `<button class="game-tab ${i === idx ? "active" : ""}" data-gidx="${i}">Game ${gm.gameNumber} (${fmtDuration(gm.durationSec)})</button>`).join("")}
        </div>
      </div>

      <div class="fearless-header" style="margin-top:10px">
        <strong>Fearless Locked Entering Game ${g.gameNumber}: ${(g.fearlessLockedEntering || []).length} champions</strong>
        <span class="muted small">Patch ${esc(g.patch || "—")}</span>
      </div>
      <div class="fearless-chips">
        ${(g.fearlessLockedEntering || []).length
          ? g.fearlessLockedEntering.map((it) => `
              <span class="fearless-chip">
                <img src="${champIconUrl(it.champion)}" onerror="this.src='${champFallbackSvg(it.champion)}'" alt="${esc(it.champion)}" />
                ${esc(it.champion)} <span class="g-tag">G${it.game}</span>
              </span>
            `).join("")
          : `<span class="muted small">Game 1 — clean slate (0 prior Fearless locks).</span>`}
      </div>
    </div>

    <div class="macro-grid">
      <div class="card">
        <div class="panel-head">
          <h3>Macro &amp; Objective Control (Game ${g.gameNumber})</h3>
          <span class="muted small">${esc(blue.name)} vs ${esc(red.name)}</span>
        </div>
        ${compareHtml}
      </div>

      <div class="card">
        <div class="panel-head">
          <h3>Objective Timeline &amp; Draft Phase</h3>
          <span class="muted small">Chronological Dragon / Voidgrub / Herald / Baron events</span>
        </div>
        <div class="timeline-strip" style="margin-bottom:12px">
          ${(g.objectivesTimeline || []).length
            ? g.objectivesTimeline.slice(0, 18).map((ev) => `
                <span class="tl-badge ${ev.side === "blue" ? "tl-blue" : "tl-red"}">
                  ${ev.elapsedSec != null ? fmtDuration(ev.elapsedSec) + " · " : ""}${esc(ev.eventType.replace("slay", ""))} (${esc(ev.player)})
                </span>
              `).join("")
            : `<span class="muted small">Objective timestamps available when streaming full GRID feed.</span>`}
        </div>
        <div class="panel-head" style="margin-top:8px">
          <h3>Game ${g.gameNumber} Draft Actions (${(g.draftActions || []).length})</h3>
        </div>
        <div class="pool-pills">
          ${(g.draftActions || []).map((a) => `
            <span class="pool-pill" style="border:1px solid ${a.side === "blue" ? "rgba(0,174,239,0.4)" : "rgba(244,63,94,0.4)"}">
              <strong style="color:${a.type === "ban" ? "#fda4af" : "#6ee7b7"}">${a.type === "ban" ? "B" : "P"}${a.seq}</strong>
              ${esc(a.champion)}
            </span>
          `).join("")}
        </div>
      </div>
    </div>

    <div class="macro-grid">
      ${renderRosterTable(blue, "var(--c9)")}
      ${renderRosterTable(red, "var(--red)")}
    </div>
  `;

  wrap.querySelectorAll("#replay-game-tabs .game-tab").forEach((btn) => {
    btn.addEventListener("click", () => onSelectGame(Number(btn.dataset.gidx)));
  });
}
