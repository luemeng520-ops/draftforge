#!/usr/bin/env python3
"""Comprehensive unit & compliance test suite for DraftForge."""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.request
from compression import zstd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from grid_engine import (  # noqa: E402
    GridRepositoryIndex,
    PRO_DRAFT_SEQUENCE,
    compute_fearless_locked,
    parse_grid_zst_series,
    parse_iso_duration_sec,
    recommend_next_draft_action,
    resolve_default_data_dir,
)
from server import DraftForgeServer  # noqa: E402


class TestDraftForgeEngine(unittest.TestCase):
    def test_zero_grid_data_inside_project_repo(self) -> None:
        """CRITICAL LICENSE GUARD: ensure zero GRID raw/derived data files live inside draftforge/."""
        forbidden_ext = {".zst", ".jsonl", ".parquet", ".sqlite", ".duckdb"}
        forbidden_dirs = {"stl-hackathon-2026-grid-starter", "meta", "lol", "val", "val-ability-supplements"}
        violations = []
        for p in ROOT.rglob("*"):
            rel_parts = p.relative_to(ROOT).parts
            if any(part in forbidden_dirs for part in rel_parts):
                violations.append(str(p.relative_to(ROOT)))
            if p.is_file() and (p.suffix.lower() in forbidden_ext or p.name == "series.csv"):
                violations.append(str(p.relative_to(ROOT)))
        self.assertEqual(violations, [], f"Forbidden GRID data detected inside repo: {violations}")

    def test_iso_duration_parser(self) -> None:
        self.assertEqual(parse_iso_duration_sec("PT30M32.879S"), 1833)
        self.assertEqual(parse_iso_duration_sec("PT1H2M3S"), 3723)
        self.assertEqual(parse_iso_duration_sec(None), 0)

    def test_fearless_lockout_accumulates_both_sides(self) -> None:
        prior = [
            {"gameNumber": 1, "bluePicks": ["Vi", "Orianna"], "redPicks": ["Skarner", "Taliyah"]},
            {"gameNumber": 2, "bluePicks": ["Azir", "Vi"], "redPicks": ["Nocturne"]},
        ]
        locked = compute_fearless_locked(prior)
        champs = [x["champion"] for x in locked]
        self.assertEqual(champs, ["Vi", "Orianna", "Skarner", "Taliyah", "Azir", "Nocturne"])
        self.assertEqual(locked[0]["game"], 1)
        self.assertEqual(locked[4]["game"], 2)

    def test_recommender_respects_fearless_and_role_coverage(self) -> None:
        res = recommend_next_draft_action({
            "stepIndex": 6,  # BP1 (Blue Pick 1)
            "fearlessLocked": ["Vi", "Orianna"],
            "bans": ["Skarner", "Kalista", "Rumble", "Azir", "K'Sante", "Rell"],
            "bluePicks": [],
            "redPicks": [],
            "allyPool": {"Vi": {"picks": 12, "winRate": 85}, "Varus": {"picks": 9, "winRate": 78}},
            "oppPool": {"Skarner": {"picks": 10, "winRate": 80}},
        })
        self.assertFalse(res["done"])
        self.assertEqual(res["slot"], "BP1")
        rec_names = [r["champion"] for r in res["recommendations"]]
        self.assertNotIn("Vi", rec_names)
        self.assertNotIn("Orianna", rec_names)
        self.assertNotIn("Skarner", rec_names)
        self.assertIn("Varus", rec_names)

    def test_synthetic_zst_stream_and_invalid_session_filtering(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "meta").mkdir()
            (d / "lol").mkdir()

            (d / "meta" / "teams.csv").write_text(
                "title,team_id,name,other_names,series_count,events,first_seen,last_seen\n"
                "lol,100,Team Alpha,,1,LCS,2026-01-01,2026-10-01\n"
                "lol,200,Team Beta,,1,LCS,2026-01-01,2026-10-01\n",
                encoding="utf-8",
            )
            (d / "meta" / "players.csv").write_text(
                "title,player_id,name,other_names,latest_team_id,latest_team_name,team_ids,series_count,first_seen,last_seen\n"
                "lol,1,TopA,,100,Team Alpha,100,1,2026-01-01,2026-10-01\n",
                encoding="utf-8",
            )
            (d / "meta" / "games.csv").write_text(
                "title,series_id,game_id,game_number,map,patch,started_at,finished,winner_team_id,team1_id,team1_name,team1_side,team1_score,team2_id,team2_name,team2_side,team2_score,session,session_valid\n"
                "lol,9001,g1,1,SR,26.18,2026-10-01T10:00:00Z,true,100,100,Team Alpha,blue,15,200,Team Beta,red,5,1,true\n"
                "lol,9001,g2_bad,2,SR,26.18,2026-10-01T11:00:00Z,true,200,100,Team Alpha,blue,1,200,Team Beta,red,9,1,false\n",
                encoding="utf-8",
            )
            (d / "meta" / "rosters.csv").write_text(
                "title,series_id,game_id,game_number,team_id,team_name,side,player_id,player_name,character_id,character_name,participation_status,session\n"
                "lol,9001,g1,1,100,Team Alpha,blue,1,TopA,c1,Rumble,active,1\n"
                "lol,9001,g2_bad,2,100,Team Alpha,blue,1,TopA,c2,Teemo,active,1\n",
                encoding="utf-8",
            )
            (d / "lol" / "series.csv").write_text(
                "series_id,event,stage,scheduled_start,teams,file\n"
                "9001,Test Cup,Finals,2026-10-01T10:00:00Z,Team Alpha vs Team Beta,lol/events_9001_grid.jsonl.zst\n",
                encoding="utf-8",
            )

            # Write a tiny valid zstd-compressed GRID envelope
            env1 = {
                "occurredAt": "2026-10-01T10:00:00Z",
                "events": [{"type": "series-started-game", "includesFullState": False}],
            }
            env2 = {
                "occurredAt": "2026-10-01T10:06:00Z",
                "events": [{
                    "type": "player-completed-slayDragon",
                    "includesFullState": True,
                    "actor": {"state": {"name": "TopA", "teamId": "100", "side": "blue"}},
                    "seriesState": {
                        "id": "9001",
                        "valid": True,
                        "teams": [{"id": "100", "name": "Team Alpha"}, {"id": "200", "name": "Team Beta"}],
                        "games": [{
                            "sequenceNumber": 1,
                            "duration": "PT25M00S",
                            "titleVersion": {"name": "26.18"},
                            "draftActions": [
                                {"sequenceNumber": 1, "type": "ban", "drafter": {"id": "100"}, "draftable": {"name": "Vi"}},
                                {"sequenceNumber": 2, "type": "pick", "drafter": {"id": "100"}, "draftable": {"name": "Rumble"}},
                            ],
                            "teams": [
                                {
                                    "id": "100", "name": "Team Alpha", "side": "blue", "won": True,
                                    "kills": 15, "deaths": 5, "firstKill": True, "netWorth": 55000,
                                    "moneyDifference": 7000, "structuresDestroyed": 8, "visionScorePerMinute": 3.1,
                                    "objectives": [{"type": "slayDragon", "completionCount": 3, "completedFirst": True}],
                                    "players": [{"name": "TopA", "character": {"name": "Rumble"}, "kills": 5, "deaths": 1, "killAssistsGiven": 6, "damagePerMinute": 710, "visionScorePerMinute": 1.3, "netWorth": 13000}],
                                },
                                {
                                    "id": "200", "name": "Team Beta", "side": "red", "won": False,
                                    "kills": 5, "deaths": 15, "firstKill": False, "netWorth": 48000,
                                    "moneyDifference": -7000, "structuresDestroyed": 2, "visionScorePerMinute": 2.4,
                                    "objectives": [],
                                    "players": [{"name": "TopB", "character": {"name": "Gnar"}, "kills": 1, "deaths": 5, "killAssistsGiven": 2, "damagePerMinute": 420, "visionScorePerMinute": 1.1, "netWorth": 10000}],
                                },
                            ],
                        }],
                    },
                }],
            }
            zst_path = d / "lol" / "events_9001_grid.jsonl.zst"
            with zstd.open(zst_path, "wt", encoding="utf-8") as zf:
                zf.write(json.dumps(env1) + "\n")
                zf.write(json.dumps(env2) + "\n")

            idx = GridRepositoryIndex.load(d)
            rep = idx.build_team_scouting_report("100")
            # Invalid session game g2_bad (Teemo) MUST be filtered out!
            self.assertEqual(rep["team"]["games"], 1)
            self.assertEqual(rep["team"]["winRate"], 100.0)
            champs = [c["champion"] for c in rep["topChampions"]]
            self.assertEqual(champs, ["Rumble"])

            macro = idx.stream_series_macro("9001")
            self.assertEqual(len(macro["games"]), 1)
            self.assertEqual(macro["games"][0]["teams"][0]["dragons"], 3)
            self.assertEqual(macro["games"][0]["objectivesTimeline"][0]["elapsedSec"], 360)

    def test_real_external_grid_dir_if_present(self) -> None:
        ext_dir = resolve_default_data_dir()
        if not (ext_dir / "meta" / "games.csv").is_file():
            self.skipTest("External STL_DATA_DIR not present on this machine")

        srv = DraftForgeServer(("127.0.0.1", 0), ext_dir)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=10) as r:
                st = json.loads(r.read().decode("utf-8"))
            self.assertEqual(st["mode"], "LIVE_GRID_LOCAL")
            self.assertGreater(st["teamsCount"], 30)
            self.assertGreater(st["seriesCount"], 700)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/teams", timeout=10) as r:
                teams = json.loads(r.read().decode("utf-8"))["teams"]
            c9 = next((t for t in teams if "cloud9" in t["name"].lower()), None)
            self.assertIsNotNone(c9, "Cloud9 Kia should be indexed in official GRID LoL dataset")

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/scout?team_id={c9['id']}", timeout=10) as r:
                scout = json.loads(r.read().decode("utf-8"))["report"]
            self.assertGreater(scout["team"]["games"], 50)
            self.assertGreater(len(scout["players"]), 4)

            local_s = next((s for s in scout["recentSeries"] if s["hasLocalFeed"]), None)
            if local_s:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/api/series/{local_s['seriesId']}/macro", timeout=20
                ) as r:
                    macro = json.loads(r.read().decode("utf-8"))["series"]
                self.assertGreaterEqual(len(macro["games"]), 3)
                # Game 2 entering fearless lockouts must equal 10 picks from Game 1
                self.assertEqual(len(macro["games"][1]["fearlessLockedEntering"]), 10)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
