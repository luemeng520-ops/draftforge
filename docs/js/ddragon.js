// Riot Data Dragon public champion catalog & portrait helper (zero GRID data).

const DDRAGON_FALLBACK_VER = "15.24.1";

const DDRAGON_OVERRIDES = {
  "K'Sante": "KSante",
  "Kai'Sa": "Kaisa",
  "Kha'Zix": "Khazix",
  "Cho'Gath": "Chogath",
  "Vel'Koz": "Velkoz",
  "Rek'Sai": "RekSai",
  "Bel'Veth": "Belveth",
  "Kog'Maw": "KogMaw",
  "Wukong": "MonkeyKing",
  "Renata Glasc": "Renata",
  "Lee Sin": "LeeSin",
  "Xin Zhao": "XinZhao",
  "Jarvan IV": "JarvanIV",
  "Miss Fortune": "MissFortune",
  "Twisted Fate": "TwistedFate",
  "Tahm Kench": "TahmKench",
  "Aurelion Sol": "AurelionSol",
  "Dr. Mundo": "DrMundo",
  "Master Yi": "MasterYi",
  "Nunu & Willump": "Nunu",
  "LeBlanc": "Leblanc",
};

export const CHAMPION_META = {
  "K'Sante": { role: "TOP", dmg: "AD", tags: ["frontline", "engage", "skirmish"] },
  "Rumble": { role: "TOP", dmg: "AP", tags: ["waveclear", "teamfight", "early"] },
  "Gnar": { role: "TOP", dmg: "AD", tags: ["engage", "frontline", "split"] },
  "Renekton": { role: "TOP", dmg: "AD", tags: ["early", "frontline", "skirmish"] },
  "Jax": { role: "TOP", dmg: "HYBRID", tags: ["split", "scaling", "skirmish"] },
  "Ambessa": { role: "TOP", dmg: "AD", tags: ["engage", "skirmish", "scaling"] },
  "Aatrox": { role: "TOP", dmg: "AD", tags: ["frontline", "skirmish", "teamfight"] },
  "Gwen": { role: "TOP", dmg: "AP", tags: ["scaling", "split", "anti-tank"] },
  "Jayce": { role: "TOP", dmg: "AD", tags: ["poke", "early", "waveclear"] },
  "Ornn": { role: "TOP", dmg: "AP", tags: ["frontline", "engage", "scaling"] },
  "Sion": { role: "TOP", dmg: "AD", tags: ["frontline", "engage", "waveclear"] },
  "Camille": { role: "TOP", dmg: "AD", tags: ["pick", "split", "scaling"] },
  "Vi": { role: "JGL", dmg: "AD", tags: ["engage", "early", "pick"] },
  "Sejuani": { role: "JGL", dmg: "AP", tags: ["frontline", "engage", "teamfight"] },
  "Maokai": { role: "JGL", dmg: "AP", tags: ["frontline", "engage", "vision"] },
  "Xin Zhao": { role: "JGL", dmg: "AD", tags: ["early", "skirmish", "frontline"] },
  "Wukong": { role: "JGL", dmg: "AD", tags: ["engage", "skirmish", "teamfight"] },
  "Skarner": { role: "JGL", dmg: "AD", tags: ["frontline", "engage", "pick"] },
  "Nocturne": { role: "JGL", dmg: "AD", tags: ["pick", "engage", "early"] },
  "Viego": { role: "JGL", dmg: "AD", tags: ["skirmish", "scaling", "reset"] },
  "Poppy": { role: "JGL", dmg: "AD", tags: ["anti-engage", "frontline", "early"] },
  "Jarvan IV": { role: "JGL", dmg: "AD", tags: ["engage", "early", "frontline"] },
  "Pantheon": { role: "JGL", dmg: "AD", tags: ["early", "pick", "skirmish"] },
  "Zyra": { role: "JGL", dmg: "AP", tags: ["waveclear", "objective", "poke"] },
  "Trundle": { role: "JGL", dmg: "AD", tags: ["anti-tank", "early", "split"] },
  "Lee Sin": { role: "JGL", dmg: "AD", tags: ["early", "skirmish", "engage"] },
  "Azir": { role: "MID", dmg: "AP", tags: ["scaling", "waveclear", "teamfight"] },
  "Orianna": { role: "MID", dmg: "AP", tags: ["waveclear", "teamfight", "scaling"] },
  "Ahri": { role: "MID", dmg: "AP", tags: ["pick", "skirmish", "waveclear"] },
  "Taliyah": { role: "MID", dmg: "AP", tags: ["waveclear", "anti-engage", "roam"] },
  "Yone": { role: "MID", dmg: "AD", tags: ["engage", "scaling", "skirmish"] },
  "Aurora": { role: "MID", dmg: "AP", tags: ["teamfight", "skirmish", "waveclear"] },
  "Sylas": { role: "MID", dmg: "AP", tags: ["skirmish", "engage", "teamfight"] },
  "Viktor": { role: "MID", dmg: "AP", tags: ["scaling", "waveclear", "teamfight"] },
  "Ryze": { role: "MID", dmg: "AP", tags: ["waveclear", "roam", "scaling"] },
  "Hwei": { role: "MID", dmg: "AP", tags: ["waveclear", "poke", "teamfight"] },
  "Galio": { role: "MID", dmg: "AP", tags: ["frontline", "engage", "roam"] },
  "Cassiopeia": { role: "MID", dmg: "AP", tags: ["scaling", "anti-engage", "skirmish"] },
  "Varus": { role: "BOT", dmg: "AD", tags: ["poke", "early", "engage"] },
  "Kalista": { role: "BOT", dmg: "AD", tags: ["early", "objective", "skirmish"] },
  "Ezreal": { role: "BOT", dmg: "HYBRID", tags: ["poke", "safe", "skirmish"] },
  "Corki": { role: "BOT", dmg: "AD", tags: ["early", "waveclear", "poke"] },
  "Kai'Sa": { role: "BOT", dmg: "HYBRID", tags: ["scaling", "skirmish", "pick"] },
  "Lucian": { role: "BOT", dmg: "AD", tags: ["early", "skirmish", "burst"] },
  "Jhin": { role: "BOT", dmg: "AD", tags: ["pick", "utility", "early"] },
  "Miss Fortune": { role: "BOT", dmg: "AD", tags: ["teamfight", "early", "waveclear"] },
  "Jinx": { role: "BOT", dmg: "AD", tags: ["scaling", "teamfight", "reset"] },
  "Zeri": { role: "BOT", dmg: "AD", tags: ["scaling", "teamfight", "skirmish"] },
  "Sivir": { role: "BOT", dmg: "AD", tags: ["waveclear", "scaling", "utility"] },
  "Ashe": { role: "BOT", dmg: "AD", tags: ["engage", "vision", "early"] },
  "Xayah": { role: "BOT", dmg: "AD", tags: ["anti-engage", "scaling", "waveclear"] },
  "Rell": { role: "SUP", dmg: "AP", tags: ["frontline", "engage", "teamfight"] },
  "Rakan": { role: "SUP", dmg: "AP", tags: ["engage", "roam", "teamfight"] },
  "Nautilus": { role: "SUP", dmg: "AP", tags: ["frontline", "engage", "pick"] },
  "Alistar": { role: "SUP", dmg: "AP", tags: ["frontline", "engage", "anti-engage"] },
  "Leona": { role: "SUP", dmg: "AP", tags: ["frontline", "engage", "early"] },
  "Braum": { role: "SUP", dmg: "AP", tags: ["frontline", "anti-engage", "skirmish"] },
  "Renata Glasc": { role: "SUP", dmg: "AP", tags: ["anti-engage", "teamfight", "utility"] },
  "Nami": { role: "SUP", dmg: "AP", tags: ["early", "utility", "skirmish"] },
  "Neeko": { role: "SUP", dmg: "AP", tags: ["engage", "early", "teamfight"] },
  "Bard": { role: "SUP", dmg: "AP", tags: ["roam", "pick", "utility"] },
};

let ddragonVersion = DDRAGON_FALLBACK_VER;

export async function initDDragon() {
  try {
    const res = await fetch("https://ddragon.leagueoflegends.com/api/versions.json");
    if (res.ok) {
      const vers = await res.json();
      if (Array.isArray(vers) && vers[0]) ddragonVersion = vers[0];
    }
  } catch (_) {
    // Offline fallback works cleanly via SVG avatar fallback
  }
  return ddragonVersion;
}

const DDRAGON_OVERRIDES_LOWER = Object.fromEntries(
  Object.entries(DDRAGON_OVERRIDES).map(([k, v]) => [k.toLowerCase(), v])
);

export function normalizeChampName(name) {
  return String(name || "").replace(/[\u2018\u2019\u02BC]/g, "'").trim();
}

export function champKey(name) {
  const norm = normalizeChampName(name);
  if (!norm) return "";
  const hit = DDRAGON_OVERRIDES_LOWER[norm.toLowerCase()];
  if (hit) return hit;
  return norm.replace(/[^A-Za-z0-9]/g, "");
}

export function champFallbackSvg(name) {
  const abbr = normalizeChampName(name || "?").replace(/[^A-Za-z0-9]/g, "").slice(0, 2).toUpperCase() || "?";
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" rx="10" fill="#142238"/><text x="50%" y="54%" dominant-baseline="middle" text-anchor="middle" fill="#00aeef" font-family="Segoe UI,Arial" font-size="22" font-weight="800">${abbr}</text></svg>`;
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}

export function champIconUrl(name) {
  const key = champKey(name);
  if (!key) return champFallbackSvg("?");
  return `https://ddragon.leagueoflegends.com/cdn/${ddragonVersion}/img/champion/${key}.png`;
}

export function champMeta(name) {
  return CHAMPION_META[normalizeChampName(name)] || { role: "FLEX", dmg: "HYBRID", tags: ["skirmish"] };
}
