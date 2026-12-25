// Pure client-side Fearless Draft Bo3/Bo5 state machine & deterministic coach recommender.
import { CHAMPION_META, champMeta } from "./ddragon.js";

export const PRO_DRAFT_SEQUENCE = [
  { side: "blue", action: "ban", slot: "BB1" },
  { side: "red", action: "ban", slot: "RB1" },
  { side: "blue", action: "ban", slot: "BB2" },
  { side: "red", action: "ban", slot: "RB2" },
  { side: "blue", action: "ban", slot: "BB3" },
  { side: "red", action: "ban", slot: "RB3" },
  { side: "blue", action: "pick", slot: "BP1" },
  { side: "red", action: "pick", slot: "RP1" },
  { side: "red", action: "pick", slot: "RP2" },
  { side: "blue", action: "pick", slot: "BP2" },
  { side: "blue", action: "pick", slot: "BP3" },
  { side: "red", action: "pick", slot: "RP3" },
  { side: "red", action: "ban", slot: "RB4" },
  { side: "blue", action: "ban", slot: "BB4" },
  { side: "red", action: "ban", slot: "RB5" },
  { side: "blue", action: "ban", slot: "BB5" },
  { side: "red", action: "pick", slot: "RP4" },
  { side: "blue", action: "pick", slot: "BP4" },
  { side: "blue", action: "pick", slot: "BP5" },
  { side: "red", action: "pick", slot: "RP5" },
];

export function createEmptyGame(gameNumber) {
  return {
    gameNumber,
    blueBans: [],
    redBans: [],
    bluePicks: [],
    redPicks: [],
    history: [], // [{side, action, slot, champion}]
    locked: false,
  };
}

export function createSeriesState(format = "Bo5") {
  const maxGames = format === "Bo3" ? 3 : 5;
  return {
    format,
    maxGames,
    currentGameIdx: 0,
    games: Array.from({ length: maxGames }, (_, i) => createEmptyGame(i + 1)),
  };
}

/**
 * Under official Fearless Draft rules, every champion picked by EITHER team in earlier
 * games of the series is globally locked for BOTH teams in all subsequent games.
 */
export function getFearlessLockedForGame(series, gameIdx) {
  const locked = [];
  const seen = new Set();
  for (let i = 0; i < gameIdx; i++) {
    const g = series.games[i];
    for (const c of g.bluePicks) {
      if (!seen.has(c)) {
        seen.add(c);
        locked.push({ champion: c, game: g.gameNumber, pickedBy: "blue" });
      }
    }
    for (const c of g.redPicks) {
      if (!seen.has(c)) {
        seen.add(c);
        locked.push({ champion: c, game: g.gameNumber, pickedBy: "red" });
      }
    }
  }
  return locked;
}

export function getUnavailableMap(series, gameIdx) {
  const map = new Map(); // champion -> {reason: 'FEARLESS'|'BANNED'|'PICKED', label}
  for (const item of getFearlessLockedForGame(series, gameIdx)) {
    map.set(item.champion, { reason: "FEARLESS", label: `LOCK G${item.game}` });
  }
  const g = series.games[gameIdx];
  for (const c of g.blueBans) map.set(c, { reason: "BANNED", label: "B-BAN" });
  for (const c of g.redBans) map.set(c, { reason: "BANNED", label: "R-BAN" });
  for (const c of g.bluePicks) map.set(c, { reason: "PICKED", label: "BLUE" });
  for (const c of g.redPicks) map.set(c, { reason: "PICKED", label: "RED" });
  return map;
}

export function applyDraftStep(series, champion) {
  const g = series.games[series.currentGameIdx];
  const stepIdx = g.history.length;
  if (stepIdx >= PRO_DRAFT_SEQUENCE.length) return false;
  const unavailable = getUnavailableMap(series, series.currentGameIdx);
  if (unavailable.has(champion)) return false;

  const step = PRO_DRAFT_SEQUENCE[stepIdx];
  if (step.action === "ban") {
    if (step.side === "blue") g.blueBans.push(champion);
    else g.redBans.push(champion);
  } else {
    if (step.side === "blue") g.bluePicks.push(champion);
    else g.redPicks.push(champion);
  }
  g.history.push({ ...step, champion });
  return true;
}

export function undoDraftStep(series) {
  const g = series.games[series.currentGameIdx];
  const last = g.history.pop();
  if (!last) return false;
  if (last.action === "ban") {
    if (last.side === "blue") g.blueBans.pop();
    else g.redBans.pop();
  } else {
    if (last.side === "blue") g.bluePicks.pop();
    else g.redPicks.pop();
  }
  return true;
}

export function computeCompProfile(picks) {
  let ap = 0, ad = 0, engage = 0, frontline = 0, scaling = 0, waveclear = 0;
  for (const c of picks) {
    const m = champMeta(c);
    if (m.dmg === "AP") ap += 1;
    else if (m.dmg === "AD") ad += 1;
    else { ap += 0.5; ad += 0.5; }
    if (m.tags.includes("engage")) engage += 1;
    if (m.tags.includes("frontline")) frontline += 1;
    if (m.tags.includes("scaling") || m.tags.includes("teamfight")) scaling += 1;
    if (m.tags.includes("waveclear") || m.tags.includes("poke")) waveclear += 1;
  }
  const n = Math.max(1, picks.length);
  return [
    { label: "AP Threat", pct: Math.min(100, Math.round((ap / 2.2) * 100)), val: `${Math.round((ap / n) * 100)}%` },
    { label: "AD Threat", pct: Math.min(100, Math.round((ad / 2.6) * 100)), val: `${Math.round((ad / n) * 100)}%` },
    { label: "Engage", pct: Math.min(100, Math.round((engage / 2.5) * 100)), val: `${engage}` },
    { label: "Frontline", pct: Math.min(100, Math.round((frontline / 2.2) * 100)), val: `${frontline}` },
    { label: "Scaling", pct: Math.min(100, Math.round((scaling / 2.5) * 100)), val: `${scaling}` },
    { label: "Waveclear", pct: Math.min(100, Math.round((waveclear / 2.2) * 100)), val: `${waveclear}` },
  ];
}

export function buildPoolLookup(report) {
  const out = {};
  if (!report || !Array.isArray(report.topChampions)) return out;
  for (const row of report.topChampions) {
    out[row.champion] = { picks: row.picks, winRate: row.winRate };
  }
  return out;
}

export function recommendLocal(series, blueReport, redReport) {
  const g = series.games[series.currentGameIdx];
  const stepIdx = g.history.length;
  if (stepIdx >= PRO_DRAFT_SEQUENCE.length) return { done: true, recommendations: [] };

  const step = PRO_DRAFT_SEQUENCE[stepIdx];
  const unavailable = getUnavailableMap(series, series.currentGameIdx);
  const allyPicks = step.side === "blue" ? g.bluePicks : g.redPicks;
  const oppPicks = step.side === "blue" ? g.redPicks : g.bluePicks;
  const allyPool = buildPoolLookup(step.side === "blue" ? blueReport : redReport);
  const oppPool = buildPoolLookup(step.side === "blue" ? redReport : blueReport);

  const filledRoles = new Set(allyPicks.map((c) => champMeta(c).role));
  const allyDmgs = allyPicks.map((c) => champMeta(c).dmg);
  const allyTags = allyPicks.flatMap((c) => champMeta(c).tags);
  const oppTags = oppPicks.flatMap((c) => champMeta(c).tags);

  const candidates = new Set([
    ...Object.keys(CHAMPION_META),
    ...Object.keys(allyPool),
    ...Object.keys(oppPool),
  ]);

  const scored = [];
  for (const champ of candidates) {
    if (unavailable.has(champ)) continue;
    const m = champMeta(champ);
    let score = 50;
    const reasons = [];

    if (step.action === "ban") {
      const op = oppPool[champ];
      if (op) {
        score += Math.min(30, op.picks * 3.2) + Math.max(0, (op.winRate - 50) * 0.45);
        reasons.push(`Denies ${op.picks}g (${Math.round(op.winRate)}% WR) comfort`);
      }
      if (m.tags.includes("engage") && !allyTags.includes("anti-engage")) {
        score += 6;
        reasons.push("Cuts hard engage");
      }
      if (!reasons.length) reasons.push("High meta ban priority");
    } else {
      if (m.role !== "FLEX" && !filledRoles.has(m.role)) {
        score += 18;
        reasons.push(`Fills open ${m.role}`);
      } else if (filledRoles.has(m.role)) {
        score -= 24;
      }
      const apCnt = allyDmgs.filter((d) => d === "AP").length;
      const adCnt = allyDmgs.filter((d) => d === "AD").length;
      if (apCnt === 0 && m.dmg === "AP" && allyPicks.length >= 1) {
        score += 11;
        reasons.push("Balances AP damage");
      } else if (adCnt === 0 && m.dmg === "AD" && allyPicks.length >= 1) {
        score += 11;
        reasons.push("Balances AD damage");
      }
      if (!allyTags.includes("engage") && m.tags.includes("engage")) {
        score += 9;
        reasons.push("Primary engage");
      }
      if (!allyTags.includes("frontline") && m.tags.includes("frontline")) {
        score += 8;
        reasons.push("Frontline anchor");
      }
      if (oppTags.includes("engage") && m.tags.includes("anti-engage")) {
        score += 9;
        reasons.push("Counters dive");
      }
      const al = allyPool[champ];
      if (al) {
        score += Math.min(18, al.picks * 2.4) + Math.max(-5, (al.winRate - 50) * 0.25);
        reasons.push(`Comfort (${al.picks}g, ${Math.round(al.winRate)}% WR)`);
      }
      const op = oppPool[champ];
      if (op && op.picks >= 3) {
        score += 6;
        reasons.push("Fearless steal");
      }
    }
    scored.push({
      champion: champ,
      role: m.role,
      dmg: m.dmg,
      score: Math.round(Math.min(99, Math.max(10, score)) * 10) / 10,
      reasons: reasons.slice(0, 2),
    });
  }
  scored.sort((a, b) => b.score - a.score || a.champion.localeCompare(b.champion));
  return { done: false, ...step, recommendations: scored.slice(0, 6) };
}
