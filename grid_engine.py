#!/usr/bin/env python3
"""DraftForge — Local GRID LoL Macro Scouting & Fearless Draft Engine.

Reads the official Sky's The Limit 2026 GRID starter repository strictly from an
external STL_DATA_DIR (default: ../stl-hackathon-2026-grid-starter) without ever
copying, committing, or redistributing GRID data files.

Requires Python 3.14+ built-in `compression.zstd` (falls back to `zstandard` if installed).
"""
from __future__ import annotations

import csv
import json
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

try:
    from compression import zstd as _stdlib_zstd

    def open_zst_text(path: Path):
        return _stdlib_zstd.open(path, "rt", encoding="utf-8")

except ImportError:  # pragma: no cover - Python <= 3.13 fallback
    import zstandard as _zstandard  # type: ignore

    def open_zst_text(path: Path):
        return _zstandard.open(path, "rt", encoding="utf-8")


# Official 20-step competitive LoL draft sequence
PRO_DRAFT_SEQUENCE: list[tuple[str, str, str]] = [
    ("blue", "ban", "BB1"),
    ("red", "ban", "RB1"),
    ("blue", "ban", "BB2"),
    ("red", "ban", "RB2"),
    ("blue", "ban", "BB3"),
    ("red", "ban", "RB3"),
    ("blue", "pick", "BP1"),
    ("red", "pick", "RP1"),
    ("red", "pick", "RP2"),
    ("blue", "pick", "BP2"),
    ("blue", "pick", "BP3"),
    ("red", "pick", "RP3"),
    ("red", "ban", "RB4"),
    ("blue", "ban", "BB4"),
    ("red", "ban", "RB5"),
    ("blue", "ban", "BB5"),
    ("red", "pick", "RP4"),
    ("blue", "pick", "BP4"),
    ("blue", "pick", "BP5"),
    ("red", "pick", "RP5"),
]

# Core champion tags for deterministic composition balance & counter coaching
CHAMPION_TAGS: dict[str, dict[str, Any]] = {
    "K'Sante": {"role": "TOP", "dmg": "AD", "tags": ["frontline", "engage", "skirmish"]},
    "Rumble": {"role": "TOP", "dmg": "AP", "tags": ["waveclear", "teamfight", "early"]},
    "Gnar": {"role": "TOP", "dmg": "AD", "tags": ["engage", "frontline", "split"]},
    "Renekton": {"role": "TOP", "dmg": "AD", "tags": ["early", "frontline", "skirmish"]},
    "Jax": {"role": "TOP", "dmg": "HYBRID", "tags": ["split", "scaling", "skirmish"]},
    "Ambessa": {"role": "TOP", "dmg": "AD", "tags": ["engage", "skirmish", "scaling"]},
    "Aatrox": {"role": "TOP", "dmg": "AD", "tags": ["frontline", "skirmish", "teamfight"]},
    "Gwen": {"role": "TOP", "dmg": "AP", "tags": ["scaling", "split", "anti-tank"]},
    "Jayce": {"role": "TOP", "dmg": "AD", "tags": ["poke", "early", "waveclear"]},
    "Ornn": {"role": "TOP", "dmg": "AP", "tags": ["frontline", "engage", "scaling"]},
    "Sion": {"role": "TOP", "dmg": "AD", "tags": ["frontline", "engage", "waveclear"]},
    "Yorick": {"role": "TOP", "dmg": "AD", "tags": ["split", "scaling"]},
    "Aurora": {"role": "MID", "dmg": "AP", "tags": ["teamfight", "skirmish", "waveclear"]},
    "Vi": {"role": "JGL", "dmg": "AD", "tags": ["engage", "early", "pick"]},
    "Sejuani": {"role": "JGL", "dmg": "AP", "tags": ["frontline", "engage", "teamfight"]},
    "Maokai": {"role": "JGL", "dmg": "AP", "tags": ["frontline", "engage", "vision"]},
    "Xin Zhao": {"role": "JGL", "dmg": "AD", "tags": ["early", "skirmish", "frontline"]},
    "Wukong": {"role": "JGL", "dmg": "AD", "tags": ["engage", "skirmish", "teamfight"]},
    "Skarner": {"role": "JGL", "dmg": "AD", "tags": ["frontline", "engage", "pick"]},
    "Nocturne": {"role": "JGL", "dmg": "AD", "tags": ["pick", "engage", "early"]},
    "Viego": {"role": "JGL", "dmg": "AD", "tags": ["skirmish", "scaling", "reset"]},
    "Poppy": {"role": "JGL", "dmg": "AD", "tags": ["anti-engage", "frontline", "early"]},
    "Jarvan IV": {"role": "JGL", "dmg": "AD", "tags": ["engage", "early", "frontline"]},
    "Pantheon": {"role": "JGL", "dmg": "AD", "tags": ["early", "pick", "skirmish"]},
    "Zyra": {"role": "JGL", "dmg": "AP", "tags": ["waveclear", "objective", "poke"]},
    "Trundle": {"role": "JGL", "dmg": "AD", "tags": ["anti-tank", "early", "split"]},
    "Naafiri": {"role": "JGL", "dmg": "AD", "tags": ["skirmish", "pick", "early"]},
    "Azir": {"role": "MID", "dmg": "AP", "tags": ["scaling", "waveclear", "teamfight"]},
    "Orianna": {"role": "MID", "dmg": "AP", "tags": ["waveclear", "teamfight", "scaling"]},
    "Ahri": {"role": "MID", "dmg": "AP", "tags": ["pick", "skirmish", "waveclear"]},
    "Taliyah": {"role": "MID", "dmg": "AP", "tags": ["waveclear", "anti-engage", "roam"]},
    "Yone": {"role": "MID", "dmg": "AD", "tags": ["engage", "scaling", "skirmish"]},
    "Corki": {"role": "MID", "dmg": "AD", "tags": ["poke", "waveclear", "early"]},
    "Sylas": {"role": "MID", "dmg": "AP", "tags": ["skirmish", "engage", "teamfight"]},
    "Viktor": {"role": "MID", "dmg": "AP", "tags": ["scaling", "waveclear", "teamfight"]},
    "Ryze": {"role": "MID", "dmg": "AP", "tags": ["waveclear", "roam", "scaling"]},
    "Hwei": {"role": "MID", "dmg": "AP", "tags": ["waveclear", "poke", "teamfight"]},
    "Galio": {"role": "MID", "dmg": "AP", "tags": ["frontline", "engage", "roam"]},
    "Cassiopeia": {"role": "MID", "dmg": "AP", "tags": ["scaling", "anti-engage", "skirmish"]},
    "Varus": {"role": "BOT", "dmg": "AD", "tags": ["poke", "early", "engage"]},
    "Kalista": {"role": "BOT", "dmg": "AD", "tags": ["early", "objective", "skirmish"]},
    "Ezreal": {"role": "BOT", "dmg": "HYBRID", "tags": ["poke", "safe", "skirmish"]},
    "Corki": {"role": "BOT", "dmg": "AD", "tags": ["early", "waveclear", "poke"]},
    "Kai'Sa": {"role": "BOT", "dmg": "HYBRID", "tags": ["scaling", "skirmish", "pick"]},
    "Lucian": {"role": "BOT", "dmg": "AD", "tags": ["early", "skirmish", "burst"]},
    "Jhin": {"role": "BOT", "dmg": "AD", "tags": ["pick", "utility", "early"]},
    "Miss Fortune": {"role": "BOT", "dmg": "AD", "tags": ["teamfight", "early", "waveclear"]},
    "Jinx": {"role": "BOT", "dmg": "AD", "tags": ["scaling", "teamfight", "reset"]},
    "Zeri": {"role": "BOT", "dmg": "AD", "tags": ["scaling", "teamfight", "skirmish"]},
    "Sivir": {"role": "BOT", "dmg": "AD", "tags": ["waveclear", "scaling", "utility"]},
    "Ashe": {"role": "BOT", "dmg": "AD", "tags": ["engage", "vision", "early"]},
    "Xayah": {"role": "BOT", "dmg": "AD", "tags": ["anti-engage", "scaling", "waveclear"]},
    "Rell": {"role": "SUP", "dmg": "AP", "tags": ["frontline", "engage", "teamfight"]},
    "Rakan": {"role": "SUP", "dmg": "AP", "tags": ["engage", "roam", "teamfight"]},
    "Nautilus": {"role": "SUP", "dmg": "AP", "tags": ["frontline", "engage", "pick"]},
    "Alistar": {"role": "SUP", "dmg": "AP", "tags": ["frontline", "engage", "anti-engage"]},
    "Leona": {"role": "SUP", "dmg": "AP", "tags": ["frontline", "engage", "early"]},
    "Braum": {"role": "SUP", "dmg": "AP", "tags": ["frontline", "anti-engage", "skirmish"]},
    "Renata Glasc": {"role": "SUP", "dmg": "AP", "tags": ["anti-engage", "teamfight", "utility"]},
    "Nami": {"role": "SUP", "dmg": "AP", "tags": ["early", "utility", "skirmish"]},
    "Neeko": {"role": "SUP", "dmg": "AP", "tags": ["engage", "early", "teamfight"]},
    "Bard": {"role": "SUP", "dmg": "AP", "tags": ["roam", "pick", "utility"]},
    "Poppy": {"role": "SUP", "dmg": "AD", "tags": ["anti-engage", "frontline", "early"]},
}


def parse_iso_duration_sec(dur: str | None) -> int:
    """Parse ISO-8601 duration like 'PT30M32.879S' into integer seconds."""
    if not dur or not isinstance(dur, str):
        return 0
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?", dur)
    if not m:
        return 0
    h = int(m.group(1) or 0)
    mins = int(m.group(2) or 0)
    secs = float(m.group(3) or 0.0)
    return int(round(h * 3600 + mins * 60 + secs))


def parse_iso_ts(ts: str | None) -> float | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def compute_fearless_locked(prior_games: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compute the exact Fearless Draft locked champion pool from prior games in a series.

    Under official 2025/2026 Fearless Draft rules, EVERY champion picked by EITHER team
    in earlier games of the series is globally unavailable to BOTH teams in subsequent games.
    """
    locked: list[dict[str, Any]] = []
    seen: set[str] = set()
    for idx, g in enumerate(prior_games, start=1):
        gnum = g.get("gameNumber", idx)
        for side_key in ("bluePicks", "redPicks"):
            side = "blue" if side_key == "bluePicks" else "red"
            for champ in g.get(side_key, []):
                if champ and champ not in seen:
                    seen.add(champ)
                    locked.append({"champion": champ, "game": gnum, "pickedBy": side})
    return locked


def _parse_bool(val: Any) -> bool:
    return str(val).strip().lower() in ("true", "1", "yes")


@dataclass
class GridRepositoryIndex:
    """In-memory read-only index built strictly from external STL_DATA_DIR."""

    data_dir: Path
    teams: dict[str, dict[str, Any]]
    players: dict[str, dict[str, Any]]
    series_index: dict[str, dict[str, Any]]
    games_by_series: dict[str, list[dict[str, Any]]]
    rosters_by_game: dict[tuple[str, str], list[dict[str, Any]]]
    team_games: dict[str, list[dict[str, Any]]]
    team_rosters: dict[str, list[dict[str, Any]]]
    available_zst_series: set[str]

    @classmethod
    def load(cls, data_dir: Path) -> "GridRepositoryIndex":
        meta_dir = data_dir / "meta"
        series_csv = data_dir / "lol" / "series.csv"
        if not meta_dir.exists() or not series_csv.exists():
            raise FileNotFoundError(
                f"GRID starter directory missing meta/ or lol/series.csv at: {data_dir}"
            )

        teams: dict[str, dict[str, Any]] = {}
        with open(meta_dir / "teams.csv", "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("title") != "lol":
                    continue
                tid = row["team_id"]
                teams[tid] = {
                    "id": tid,
                    "name": row["name"],
                    "otherNames": row.get("other_names", ""),
                    "seriesCount": int(row.get("series_count") or 0),
                    "events": row.get("events", ""),
                    "firstSeen": row.get("first_seen", ""),
                    "lastSeen": row.get("last_seen", ""),
                }

        players: dict[str, dict[str, Any]] = {}
        with open(meta_dir / "players.csv", "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("title") != "lol":
                    continue
                players[row["player_id"]] = {
                    "id": row["player_id"],
                    "name": row["name"],
                    "latestTeamId": row.get("latest_team_id", ""),
                    "latestTeamName": row.get("latest_team_name", ""),
                    "seriesCount": int(row.get("series_count") or 0),
                }

        series_index: dict[str, dict[str, Any]] = {}
        available_zst: set[str] = set()
        with open(series_csv, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                sid = row["series_id"]
                rel = row["file"]
                zst_exists = (data_dir / rel).is_file()
                if zst_exists:
                    available_zst.add(sid)
                series_index[sid] = {
                    "seriesId": sid,
                    "event": row.get("event", ""),
                    "stage": row.get("stage", ""),
                    "scheduledStart": row.get("scheduled_start", ""),
                    "teamsLabel": row.get("teams", ""),
                    "file": rel,
                    "hasLocalFeed": zst_exists,
                }

        games_by_series: dict[str, list[dict[str, Any]]] = defaultdict(list)
        team_games: dict[str, list[dict[str, Any]]] = defaultdict(list)
        valid_game_keys: set[tuple[str, str]] = set()
        with open(meta_dir / "games.csv", "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("title") != "lol":
                    continue
                # Respect AGENTS.md caveat: exclude invalid sessions (58 series have valid: false)
                if "session_valid" in row and not _parse_bool(row["session_valid"]):
                    continue
                if "finished" in row and not _parse_bool(row["finished"]):
                    continue
                sid = row["series_id"]
                gid = row["game_id"]
                valid_game_keys.add((sid, gid))
                rec = {
                    "seriesId": sid,
                    "gameId": gid,
                    "gameNumber": int(row.get("game_number") or 1),
                    "patch": row.get("patch", ""),
                    "startedAt": row.get("started_at", ""),
                    "winnerTeamId": row.get("winner_team_id", ""),
                    "team1Id": row.get("team1_id", ""),
                    "team1Name": row.get("team1_name", ""),
                    "team1Side": (row.get("team1_side") or "").lower(),
                    "team1Score": int(row.get("team1_score") or 0),
                    "team2Id": row.get("team2_id", ""),
                    "team2Name": row.get("team2_name", ""),
                    "team2Side": (row.get("team2_side") or "").lower(),
                    "team2Score": int(row.get("team2_score") or 0),
                }
                games_by_series[sid].append(rec)
                if rec["team1Id"]:
                    team_games[rec["team1Id"]].append(rec)
                if rec["team2Id"]:
                    team_games[rec["team2Id"]].append(rec)

        for sid in games_by_series:
            games_by_series[sid].sort(key=lambda g: g["gameNumber"])

        rosters_by_game: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        team_rosters: dict[str, list[dict[str, Any]]] = defaultdict(list)
        with open(meta_dir / "rosters.csv", "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("title") != "lol":
                    continue
                key = (row["series_id"], row["game_id"])
                if key not in valid_game_keys:
                    continue
                rec = {
                    "seriesId": row["series_id"],
                    "gameId": row["game_id"],
                    "gameNumber": int(row.get("game_number") or 1),
                    "teamId": row["team_id"],
                    "teamName": row.get("team_name", ""),
                    "side": (row.get("side") or "").lower(),
                    "playerId": row["player_id"],
                    "playerName": row.get("player_name", ""),
                    "champion": row.get("character_name", ""),
                }
                rosters_by_game[key].append(rec)
                team_rosters[rec["teamId"]].append(rec)

        return cls(
            data_dir=data_dir,
            teams=teams,
            players=players,
            series_index=series_index,
            games_by_series=dict(games_by_series),
            rosters_by_game=dict(rosters_by_game),
            team_games=dict(team_games),
            team_rosters=dict(team_rosters),
            available_zst_series=available_zst,
        )

    def list_teams(self) -> list[dict[str, Any]]:
        out = []
        for tid, t in self.teams.items():
            games = self.team_games.get(tid, [])
            if not games:
                continue
            wins = sum(1 for g in games if g["winnerTeamId"] == tid)
            sids = {g["seriesId"] for g in games}
            local_feeds = sum(1 for sid in sids if sid in self.available_zst_series)
            out.append({
                "id": tid,
                "name": t["name"],
                "games": len(games),
                "wins": wins,
                "winRate": round(wins / len(games) * 100, 1),
                "seriesCount": len(sids),
                "localFeedsCount": local_feeds,
                "lastSeen": t["lastSeen"],
            })
        # Surface teams with downloaded local .zst feeds (like Cloud9 Kia) and high game count first
        out.sort(key=lambda x: (-x["localFeedsCount"], -x["games"], x["name"]))
        return out

    def build_team_scouting_report(self, team_id: str) -> dict[str, Any]:
        if team_id not in self.teams:
            raise KeyError(f"Unknown team_id: {team_id}")
        team = self.teams[team_id]
        games = self.team_games.get(team_id, [])
        game_win_map = {(g["seriesId"], g["gameId"]): (g["winnerTeamId"] == team_id) for g in games}
        game_side_map: dict[tuple[str, str], str] = {}
        game_num_map: dict[tuple[str, str], int] = {}

        blue_g = blue_w = red_g = red_w = 0
        late_g = late_w = 0  # Game 3-5 Fearless depth performance
        series_map: dict[str, list[dict[str, Any]]] = defaultdict(list)

        for g in games:
            side = g["team1Side"] if g["team1Id"] == team_id else g["team2Side"]
            won = g["winnerTeamId"] == team_id
            game_side_map[(g["seriesId"], g["gameId"])] = side
            game_num_map[(g["seriesId"], g["gameId"])] = g["gameNumber"]
            if side == "blue":
                blue_g += 1
                blue_w += int(won)
            elif side == "red":
                red_g += 1
                red_w += int(won)
            if g["gameNumber"] >= 3:
                late_g += 1
                late_w += int(won)
            series_map[g["seriesId"]].append(g)

        # Champion pool & per-player Fearless exhaustion analytics
        champ_picks: Counter[str] = Counter()
        champ_wins: Counter[str] = Counter()
        champ_blue: Counter[str] = Counter()
        champ_red: Counter[str] = Counter()
        player_champs: dict[str, Counter[str]] = defaultdict(Counter)
        player_wins: dict[str, Counter[str]] = defaultdict(Counter)
        player_games: Counter[str] = Counter()
        player_late_games: Counter[str] = Counter()

        for r in self.team_rosters.get(team_id, []):
            key = (r["seriesId"], r["gameId"])
            won = game_win_map.get(key, False)
            side = game_side_map.get(key, r["side"])
            gnum = game_num_map.get(key, r["gameNumber"])
            champ = r["champion"]
            pname = r["playerName"]
            if not champ:
                continue
            champ_picks[champ] += 1
            if won:
                champ_wins[champ] += 1
            if side == "blue":
                champ_blue[champ] += 1
            elif side == "red":
                champ_red[champ] += 1
            player_champs[pname][champ] += 1
            if won:
                player_wins[pname][champ] += 1
            player_games[pname] += 1
            if gnum >= 3:
                player_late_games[pname] += 1

        top_champions = []
        for champ, cnt in champ_picks.most_common(18):
            w = champ_wins[champ]
            top_champions.append({
                "champion": champ,
                "picks": cnt,
                "wins": w,
                "winRate": round(w / cnt * 100, 1),
                "bluePicks": champ_blue[champ],
                "redPicks": champ_red[champ],
                "role": CHAMPION_TAGS.get(champ, {}).get("role", "FLEX"),
            })

        # Keep active core roster (top 5-7 players by games played)
        players_out = []
        for pname, gp in player_games.most_common(7):
            c_counter = player_champs[pname]
            unique_cnt = len(c_counter)
            # Comfort picks = played >= 3 times (or >= 2 for small sample)
            comfort_thresh = 3 if gp >= 15 else 2
            comfort_picks = [c for c, n in c_counter.most_common() if n >= comfort_thresh]
            # Fearless exhaustion risk: fewer than 5 comfort picks -> high risk in Bo5
            if len(comfort_picks) <= 3:
                risk = "HIGH"
            elif len(comfort_picks) <= 5:
                risk = "MEDIUM"
            else:
                risk = "LOW"
            top_pool = [
                {
                    "champion": c,
                    "games": n,
                    "winRate": round(player_wins[pname][c] / n * 100, 1),
                }
                for c, n in c_counter.most_common(6)
            ]
            players_out.append({
                "name": pname,
                "games": gp,
                "uniqueChampions": unique_cnt,
                "comfortPoolCount": len(comfort_picks),
                "fearlessExhaustionRisk": risk,
                "lateSeriesGames": player_late_games[pname],
                "topPool": top_pool,
            })

        # Recent series list (with flag showing whether local .zst macro replay is present)
        recent_series = []
        for sid, sgames in series_map.items():
            smeta = self.series_index.get(sid, {})
            sgames_sorted = sorted(sgames, key=lambda x: x["gameNumber"])
            tw = sum(1 for g in sgames_sorted if g["winnerTeamId"] == team_id)
            ow = len(sgames_sorted) - tw
            g0 = sgames_sorted[0]
            opp_name = g0["team2Name"] if g0["team1Id"] == team_id else g0["team1Name"]
            recent_series.append({
                "seriesId": sid,
                "event": smeta.get("event", ""),
                "stage": smeta.get("stage", ""),
                "scheduledStart": smeta.get("scheduledStart", g0.get("startedAt", "")),
                "opponent": opp_name,
                "score": f"{tw}-{ow}",
                "gamesPlayed": len(sgames_sorted),
                "hasLocalFeed": sid in self.available_zst_series,
            })
        recent_series.sort(key=lambda x: x["scheduledStart"], reverse=True)

        total_g = len(games)
        total_w = sum(1 for g in games if g["winnerTeamId"] == team_id)
        blue_wr = round(blue_w / blue_g * 100, 1) if blue_g else 0.0
        red_wr = round(red_w / red_g * 100, 1) if red_g else 0.0
        late_wr = round(late_w / late_g * 100, 1) if late_g else 0.0

        # Deterministic coach anti-strat brief
        brief = []
        if blue_g >= 5 and red_g >= 5 and abs(blue_wr - red_wr) >= 8.0:
            strong = "Blue" if blue_wr > red_wr else "Red"
            weak = "Red" if strong == "Blue" else "Blue"
            brief.append(
                f"Side-selection leverage: {team['name']} wins {max(blue_wr, red_wr)}% on {strong} vs {min(blue_wr, red_wr)}% on {weak} — force them onto {weak} side in Game 1/3/5."
            )
        if top_champions:
            c0 = top_champions[0]
            brief.append(
                f"Primary draft anchor: {c0['champion']} ({c0['picks']} picks, {c0['winRate']}% WR). Deny in Phase 1 or trade power pick in Game 1 so Fearless rules lock it out for the rest of the series."
            )
        high_risk_players = [p["name"] for p in players_out if p["fearlessExhaustionRisk"] == "HIGH"]
        if high_risk_players:
            brief.append(
                f"Fearless Game 3–5 pinch target: {', '.join(high_risk_players[:2])} show narrow comfort pools (<=3 multi-game picks) — pinch their signature picks in Game 2/3 bans."
            )
        if late_g >= 3:
            brief.append(
                f"Deep-series stamina: {late_wr}% WR in Games 3–5 ({late_w}/{late_g} games). {'Press series length and tax champion pools.' if late_wr < 50 else 'Prioritize Game 1–2 tempo to avoid deep-series adaptation.'}"
            )

        return {
            "sourceMode": "LIVE_GRID_LOCAL",
            "team": {
                "id": team_id,
                "name": team["name"],
                "games": total_g,
                "wins": total_w,
                "winRate": round(total_w / total_g * 100, 1) if total_g else 0.0,
                "blueSide": {"games": blue_g, "wins": blue_w, "winRate": blue_wr},
                "redSide": {"games": red_g, "wins": red_w, "winRate": red_wr},
                "lateSeries": {"games": late_g, "wins": late_w, "winRate": late_wr},
            },
            "topChampions": top_champions,
            "players": players_out,
            "recentSeries": recent_series[:20],
            "coachBrief": brief,
        }

    def stream_series_macro(self, series_id: str) -> dict[str, Any]:
        """Stream a single local GRID .jsonl.zst series feed on demand (never writes to disk)."""
        if series_id not in self.series_index:
            raise KeyError(f"Unknown series_id: {series_id}")
        smeta = self.series_index[series_id]
        feed_path = self.data_dir / smeta["file"]
        if not feed_path.is_file():
            raise FileNotFoundError(
                f"Local GRID feed not downloaded for series {series_id}: {smeta['file']}. "
                "Point STL_DATA_DIR at the full stl-hackathon-2026-grid-starter clone."
            )
        return parse_grid_zst_series(feed_path, smeta)


def parse_grid_zst_series(feed_path: Path, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    """Stream-parse a GRID LoL `.jsonl.zst` file into per-game Fearless Draft & Macro telemetry."""
    last_full_state: dict[str, Any] | None = None
    envelopes = 0
    timeline_events: list[dict[str, Any]] = []
    game_start_ts: dict[int, float] = {}
    current_game_idx = 0

    with open_zst_text(feed_path) as f:
        for line in f:
            envelopes += 1
            env = json.loads(line)
            occ = env.get("occurredAt")
            occ_ts = parse_iso_ts(occ)
            for ev in env.get("events", []):
                etype = ev.get("type", "")
                if ev.get("includesFullState") and ev.get("seriesState"):
                    last_full_state = ev["seriesState"]
                if etype == "series-started-game":
                    current_game_idx += 1
                    if occ_ts is not None:
                        game_start_ts[current_game_idx] = occ_ts
                elif etype in (
                    "player-completed-slayDragon",
                    "player-completed-slayVoidGrub",
                    "player-completed-slayRiftHerald",
                    "player-completed-slayBaron",
                    "player-completed-slayElderDragon",
                ):
                    st = ev.get("actor", {}).get("state", {})
                    g_start = game_start_ts.get(current_game_idx)
                    rel_sec = int(max(0, round(occ_ts - g_start))) if (occ_ts and g_start) else None
                    timeline_events.append({
                        "gameNumber": max(1, current_game_idx),
                        "eventType": etype.replace("player-completed-", ""),
                        "player": st.get("name", ""),
                        "teamId": str(st.get("teamId", "")),
                        "side": st.get("side", ""),
                        "elapsedSec": rel_sec,
                    })

    if not last_full_state:
        raise ValueError(f"No includesFullState snapshot found in {feed_path.name}")

    series_teams = {str(t["id"]): t.get("name", str(t["id"])) for t in last_full_state.get("teams", [])}
    games_out: list[dict[str, Any]] = []
    cumulative_fearless: list[dict[str, Any]] = []
    seen_fearless: set[str] = set()

    for g in last_full_state.get("games", []):
        gnum = int(g.get("sequenceNumber") or (len(games_out) + 1))
        dur_sec = (g.get("clock") or {}).get("currentSeconds") or parse_iso_duration_sec(g.get("duration"))
        draft_actions = sorted(g.get("draftActions", []), key=lambda a: int(a.get("sequenceNumber") or 0))
        teams_by_id: dict[str, dict[str, Any]] = {}
        teams_out: list[dict[str, Any]] = []
        blue_picks: list[str] = []
        red_picks: list[str] = []

        for t in g.get("teams", []):
            tid = str(t["id"])
            side = (t.get("side") or "").lower()
            obj_map = {o.get("type"): o for o in t.get("objectives", []) if o.get("type")}

            def obj_cnt(key: str) -> int:
                return int((obj_map.get(key) or {}).get("completionCount") or 0)

            def obj_first(key: str) -> bool:
                return bool((obj_map.get(key) or {}).get("completedFirst"))

            plates = (
                obj_cnt("destroyTurretPlateTop1")
                + obj_cnt("destroyTurretPlateMid1")
                + obj_cnt("destroyTurretPlateBot1")
            )
            players_list = []
            for p in t.get("players", []):
                ch_name = (p.get("character") or {}).get("name", "")
                if ch_name:
                    if side == "blue":
                        blue_picks.append(ch_name)
                    elif side == "red":
                        red_picks.append(ch_name)
                players_list.append({
                    "name": p.get("name", ""),
                    "champion": ch_name,
                    "kills": int(p.get("kills") or 0),
                    "deaths": int(p.get("deaths") or 0),
                    "assists": int(p.get("killAssistsGiven") or 0),
                    "dpm": round(float(p.get("damagePerMinute") or 0.0), 1),
                    "vspm": round(float(p.get("visionScorePerMinute") or 0.0), 2),
                    "netWorth": int(p.get("netWorth") or 0),
                })

            trec = {
                "id": tid,
                "name": t.get("name") or series_teams.get(tid, tid),
                "side": side,
                "won": bool(t.get("won")),
                "kills": int(t.get("kills") or 0),
                "deaths": int(t.get("deaths") or 0),
                "firstBlood": bool(t.get("firstKill")),
                "netWorth": int(t.get("netWorth") or 0),
                "goldDiff": int(t.get("moneyDifference") or 0),
                "towers": int(t.get("structuresDestroyed") or obj_cnt("destroyTower")),
                "firstTower": obj_first("destroyTower"),
                "dragons": obj_cnt("slayDragon"),
                "firstDragon": obj_first("slayDragon"),
                "voidGrubs": obj_cnt("slayVoidGrub"),
                "heralds": obj_cnt("slayRiftHerald"),
                "barons": obj_cnt("slayBaron"),
                "plates": plates,
                "vspm": round(float(t.get("visionScorePerMinute") or 0.0), 2),
                "players": players_list,
            }
            teams_by_id[tid] = trec
            teams_out.append(trec)

        formatted_draft = []
        for act in draft_actions:
            drafter_id = str((act.get("drafter") or {}).get("id", ""))
            dteam = teams_by_id.get(drafter_id, {})
            formatted_draft.append({
                "seq": int(act.get("sequenceNumber") or 0),
                "type": act.get("type", ""),
                "teamId": drafter_id,
                "teamName": dteam.get("name") or series_teams.get(drafter_id, drafter_id),
                "side": dteam.get("side", ""),
                "champion": (act.get("draftable") or {}).get("name", ""),
            })

        # Track Fearless lockout entering this game, then add this game's picks
        locked_before = list(cumulative_fearless)
        for side_label, plist in (("blue", blue_picks), ("red", red_picks)):
            for ch in plist:
                if ch and ch not in seen_fearless:
                    seen_fearless.add(ch)
                    cumulative_fearless.append({"champion": ch, "game": gnum, "pickedBy": side_label})

        games_out.append({
            "gameNumber": gnum,
            "durationSec": dur_sec,
            "patch": (g.get("titleVersion") or {}).get("name", "") if isinstance(g.get("titleVersion"), dict) else str(g.get("titleVersion") or ""),
            "teams": teams_out,
            "bluePicks": blue_picks,
            "redPicks": red_picks,
            "draftActions": formatted_draft,
            "fearlessLockedEntering": locked_before,
            "objectivesTimeline": [e for e in timeline_events if e["gameNumber"] == gnum],
        })

    return {
        "seriesId": str(last_full_state.get("id") or (meta or {}).get("seriesId", "")),
        "event": (meta or {}).get("event", ""),
        "stage": (meta or {}).get("stage", ""),
        "scheduledStart": (meta or {}).get("scheduledStart", ""),
        "teamsLabel": (meta or {}).get("teamsLabel", " vs ".join(series_teams.values())),
        "valid": bool(last_full_state.get("valid", True)),
        "envelopesStreamed": envelopes,
        "games": games_out,
        "fearlessTotalLockedAfterSeries": len(cumulative_fearless),
    }


def recommend_next_draft_action(payload: dict[str, Any]) -> dict[str, Any]:
    """Deterministic Fearless Draft coach recommender (transparent multi-factor scoring)."""
    step_idx = int(payload.get("stepIndex", 0))
    if step_idx >= len(PRO_DRAFT_SEQUENCE):
        return {"done": True, "recommendations": []}

    side, action, slot = PRO_DRAFT_SEQUENCE[step_idx]
    fearless_locked = set(payload.get("fearlessLocked", []))
    current_bans = set(payload.get("bans", []))
    blue_picks = list(payload.get("bluePicks", []))
    red_picks = list(payload.get("redPicks", []))
    unavailable = fearless_locked | current_bans | set(blue_picks) | set(red_picks)

    ally_picks = blue_picks if side == "blue" else red_picks
    opp_picks = red_picks if side == "blue" else blue_picks
    ally_pool = payload.get("allyPool", {})  # {champ: {picks, winRate}}
    opp_pool = payload.get("oppPool", {})

    filled_roles = {CHAMPION_TAGS.get(c, {}).get("role") for c in ally_picks if c in CHAMPION_TAGS}
    ally_dmgs = [CHAMPION_TAGS.get(c, {}).get("dmg") for c in ally_picks if c in CHAMPION_TAGS]
    ally_tags = [t for c in ally_picks for t in CHAMPION_TAGS.get(c, {}).get("tags", [])]
    opp_tags = [t for c in opp_picks for t in CHAMPION_TAGS.get(c, {}).get("tags", [])]

    candidates = set(CHAMPION_TAGS.keys()) | set(ally_pool.keys()) | set(opp_pool.keys())
    scored: list[dict[str, Any]] = []

    for champ in sorted(candidates):
        if champ in unavailable:
            continue
        meta = CHAMPION_TAGS.get(champ, {"role": "FLEX", "dmg": "HYBRID", "tags": []})
        score = 50.0
        reasons: list[str] = []

        if action == "ban":
            # Prioritize denying opponent's high-frequency, high-winrate comfort picks
            op = opp_pool.get(champ)
            if op:
                picks = float(op.get("picks", 0))
                wr = float(op.get("winRate", 50))
                score += min(30.0, picks * 3.2) + max(0.0, (wr - 50.0) * 0.45)
                reasons.append(f"Opponent priority ({int(picks)}g, {wr:.0f}% WR)")
            # Extra bonus if banning a flex or strong engage against our current picks
            if "engage" in meta["tags"] and "anti-engage" not in ally_tags:
                score += 6.0
                reasons.append("Denies hard engage into comp")
            if not reasons:
                reasons.append("High pro meta priority deny")
        else:
            # PICK scoring: open role + damage balance + teamfight/engage needs + team comfort
            if meta["role"] not in filled_roles and meta["role"] != "FLEX":
                score += 18.0
                reasons.append(f"Fills open {meta['role']} slot")
            elif meta["role"] in filled_roles:
                score -= 24.0

            ap_cnt = ally_dmgs.count("AP")
            ad_cnt = ally_dmgs.count("AD")
            if ap_cnt == 0 and meta["dmg"] == "AP" and len(ally_picks) >= 1:
                score += 11.0
                reasons.append("Balances AP threat")
            elif ad_cnt == 0 and meta["dmg"] == "AD" and len(ally_picks) >= 1:
                score += 11.0
                reasons.append("Balances AD threat")

            if "engage" not in ally_tags and "engage" in meta["tags"]:
                score += 9.0
                reasons.append("Adds primary engage")
            if "frontline" not in ally_tags and "frontline" in meta["tags"]:
                score += 8.0
                reasons.append("Adds frontline")
            if "engage" in opp_tags and "anti-engage" in meta["tags"]:
                score += 9.0
                reasons.append("Counters opponent dive/engage")

            al = ally_pool.get(champ)
            if al:
                picks = float(al.get("picks", 0))
                wr = float(al.get("winRate", 50))
                score += min(18.0, picks * 2.4) + max(-5.0, (wr - 50.0) * 0.25)
                reasons.append(f"Team comfort ({int(picks)}g, {wr:.0f}% WR)")

            op = opp_pool.get(champ)
            if op and float(op.get("picks", 0)) >= 3:
                score += 6.0
                reasons.append("Fearless pinch-steal from opponent")

        scored.append({
            "champion": champ,
            "role": meta["role"],
            "dmg": meta["dmg"],
            "score": round(min(99.0, max(10.0, score)), 1),
            "reasons": reasons[:3] or ["Solid flexible pick"],
        })

    scored.sort(key=lambda x: (-x["score"], x["champion"]))
    return {
        "done": False,
        "side": side,
        "action": action,
        "slot": slot,
        "recommendations": scored[:6],
    }


def resolve_default_data_dir() -> Path:
    env_dir = os.environ.get("STL_DATA_DIR")
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return (Path(__file__).resolve().parent.parent / "stl-hackathon-2026-grid-starter").resolve()
