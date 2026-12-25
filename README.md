# DraftForge — LoL Macro Scouting & Fearless Draft Command Center

**Built for the Cloud9 × JetBrains *Sky's The Limit 2026* Hackathon (Category 2: League of Legends Macro Scouting & Draft Management System).**

> **Live Demo (Zero-Setup Static Mode)**: `https://luemeng520-ops.github.io/draftforge/`  
> **AI Workflow Story (`$1,000` Bonus Submission)**: [AI_SHOWCASE.md](AI_SHOWCASE.md)

---

## Why DraftForge?

Modern pro League of Legends (2025–2026 LCK / LEC / LTA / LCS) runs on **Fearless Draft**, where every champion picked by *either* team is locked out for the rest of the Bo3 or Bo5 series. By Game 4 or Game 5, **30–40 meta champions are gone**, breaking traditional static spreadsheets and exposing hidden comfort-pool cliffs.

**DraftForge** replaces scattered spreadsheets with a unified coaching command center that operates in **two seamless modes**:

1. **Live Local GRID Mode (`python server.py`)**: Streams the official `stl-hackathon-2026-grid-starter` repository (`745` real pro LoL series, `meta/*.csv`, and `.jsonl.zst` event feeds) directly on your machine using **Python 3.14's built-in `compression.zstd`** with zero third-party pip packages and zero disk decompression bloat.
2. **Instant Static Demo Mode (`docs/` on GitHub Pages)**: Launches immediately in any browser with **zero proprietary GRID data redistributed**, powered by Riot Data Dragon public champion portraits and clearly labeled synthetic illustrative 2026 pro scenarios.

---

## Key Capabilities

- **Modular Bo3 / Bo5 Fearless Draft Board**:
  - Enforces the official 20-step competitive draft order (`BB1–RB3 -> BP1–RP3 -> RB4–BB5 -> RP4–RP5`).
  - Automatically locks every champion picked across prior games (`LOCK G1`, `LOCK G2`, …) for both teams and prevents illegal re-picks.
  - Real-time **Composition Profile Bars** (AP/AD damage split, Engage, Frontline, Scaling, Waveclear).
  - **Deterministic Coach Recommendation Engine**: Scores candidate bans & picks transparently using opponent priority/win rate, open role slots, damage balance, dive/anti-engage counters, and Fearless pinch-steals.
  - **Fearless Pool Exhaustion Radar**: Live Game 1–5 per-player meter flagging `HIGH` / `MEDIUM` / `LOW` comfort-pool depletion risk.
  - One-click **Export Series JSON** and **Print Coach Brief**.
- **Opponent Macro Scouting & Anti-Strat Brief**:
  - Respects `AGENTS.md` GRID data caveats: joins strictly on `(title='lol', id)` and filters out invalid/unfinished sessions (`session_valid == true`).
  - Quantifies Blue vs. Red side splits, Games 3–5 deep-series win rates, champion priority side-bars, and per-player comfort depth.
  - Auto-generates actionable pre-match anti-strat bullets (side selection leverage, Phase 1 denials, Game 3–5 Fearless pinch targets).
- **On-Demand `.jsonl.zst` Series Macro Replay**:
  - Streams any local `lol/events_{seriesId}_grid.jsonl.zst` line-by-line (never writes decompressed files to disk).
  - Reconstructs exact 20-step draft orders, entering Fearless lockouts, chronological objective timelines (Dragon, Voidgrub, Rift Herald, Baron, Elder), side-by-side macro bars (Kills, Net Worth, Towers, Plates, Objectives, Vision/min), and 10-player box scores.

---

## Architecture

```text
hackathon/
├── stl-hackathon-2026-grid-starter/   ← External official GRID data (NEVER committed)
└── draftforge/                        ← This MIT-licensed repository
    ├── .idea/                         ← JetBrains PyCharm 2026.3.2 project & run config
    ├── grid_engine.py                 ← Python 3.14 zstd streaming parser & Fearless engine
    ├── server.py                      ← Zero-dependency HTTP API + static docs/ server
    ├── docs/                          ← Standalone GitHub Pages frontend (HTML/CSS/ES modules)
    │   ├── index.html
    │   ├── styles.css
    │   ├── app.js
    │   └── js/{ddragon,synthetic-data,draft-engine,macro-view}.js
    ├── tests/test_grid_engine.py      ← Unit, live-API, and zero-GRID-leak compliance tests
    ├── AI_SHOWCASE.md                 ← JetBrains + AI workflow case study
    └── LICENSE                        ← MIT License
```

---

## How to Run Locally (Live GRID Mode)

### Prerequisites
- **Python 3.14+** (uses built-in `compression.zstd`; on Python 3.13 or earlier, run `pip install zstandard`).
- *(Optional)* Clone the official GRID starter data **next to** (not inside!) this repo:
  ```bash
  git clone --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git
  cd stl-hackathon-2026-grid-starter
  git sparse-checkout set lol meta
  ```

### Start the Command Center
```bash
cd draftforge
python server.py --port 8790 --data-dir ../stl-hackathon-2026-grid-starter
```
Open **`http://127.0.0.1:8790`** in your browser.
- If `STL_DATA_DIR` points to `stl-hackathon-2026-grid-starter`, the top badge turns green (**`LIVE LOCAL GRID`**) and loads all real LoL teams (including **Cloud9 Kia**) and `.jsonl.zst` series replays.
- Without `STL_DATA_DIR`, DraftForge cleanly falls back to **`STATIC DEMO MODE`** with synthetic illustrative scenarios.

### Run the Test & Compliance Suite
```bash
python -m unittest discover -s tests -v
```
Includes an automated license guard (`test_zero_grid_data_inside_project_repo`) verifying that **zero** `.zst`, `.jsonl`, `meta/`, or `series.csv` files exist anywhere inside the repository.

---

## Built With JetBrains

Developed and configured with **JetBrains PyCharm 2026.3.2** (see `.idea/runConfigurations/DraftForge_Server.xml` and [AI_SHOWCASE.md](AI_SHOWCASE.md) for the full JetBrains + AI-assisted engineering workflow).

## Data License Compliance

This repository contains **zero** GRID match feeds, metadata tables, or derived GRID extracts. All `.zst`, `.jsonl`, `meta/`, and `series.csv` paths are explicitly excluded in `.gitignore` and verified by automated unit tests before every push. Licensed under the [MIT License](LICENSE).
