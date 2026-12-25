# AI-Powered Workflow Story — Building DraftForge with JetBrains PyCharm & AI Agents

**Bonus Prize Submission (`Best AI-Powered Workflow Story`) · Cloud9 × JetBrains *Sky's The Limit 2026***

## The Challenge: Zero Spreadsheets, Strict Data Compliance, 745 Compressed Pro Matches

Building a coaching-grade League of Legends **Fearless Draft & Macro Scouting** tool during a tight hackathon window presented three tricky engineering constraints at once:

1. **High-density binary event feeds**: Each GRID LoL series is a zstd-compressed `.jsonl.zst` stream containing `3,500–5,000+` envelopes that expand `50–150×` uncompressed.
2. **Strict data-licensing isolation**: Raw GRID files and derived extracts must *never* touch our Git repository or public hosting, yet judges need both a **1-click live web demo** and a **local full-fidelity GRID engine**.
3. **Domain correctness**: Official 2025–2026 **Fearless Draft** locks champions across *both* teams across Games 1–5, and `meta/games.csv` contains 58 invalid/incomplete series (`session_valid=false`) that would quietly poison win-rate calculations if missed.

---

## How JetBrains PyCharm + AI-Assisted Workflows Accelerated the Build

As a first-time JetBrains user exploring **JetBrains PyCharm 2026.3.2** alongside AI coding workflows (`AGENTS.md`-driven agentic planning + PyCharm run configurations & inspections), I structured the workflow into four tight feedback loops:

### 1. Schema-First Streaming Without Decompressing Gigabytes
Instead of manually unpacking `1.4 GB` of match feeds, I fed the official `AGENTS.md` contract into our planning loop and wrote a 30-line Python 3.14 `compression.zstd` streaming probe inside **PyCharm**. Within one run, we mapped every LoL objective key (`slayDragon`, `slayVoidGrub`, `slayRiftHerald`, `slayBaron`, `destroyTurretPlate*`, `draftActions[]`, `firstKill`, `moneyDifference`) straight from the final `includesFullState: true` snapshot—eliminating hours of trial-and-error JSON parsing.

### 2. Shared PyCharm Run Configuration for Zero-Friction Dual-Mode Testing
Configuring `.idea/runConfigurations/DraftForge_Server.xml` with `STL_DATA_DIR=../stl-hackathon-2026-grid-starter` let me flip between:
- **Live Local GRID Mode** (`python server.py --port 8790`) streaming real 2026 LCS **Cloud9 Kia** Bo5 Fearless series (`3000378`, `3000374`, `3000372`), and
- **Static GitHub Pages Mode** (`docs/`) verifying clean fallback to Riot Data Dragon portraits and synthetic illustrative teams.

### 3. Automated License Guardrails in Unit Tests
One of the biggest risks when pairing AI code generation with proprietary datasets is accidentally staging a data file or cache. Instead of relying on memory, I paired `.gitignore` with an automated unit test (`test_zero_grid_data_inside_project_repo` in `tests/test_grid_engine.py`) run right inside PyCharm's test runner—immediately failing the suite if any `.zst`, `.jsonl`, `meta/`, or `series.csv` file ever enters the repo tree.

### 4. Visual Verification Loop (Playwright + Live Cloud9 Kia Data)
After generating the 3-column Fearless Draft board, Coach Recommendation Engine, Fearless Pool Exhaustion Radar, and `.jsonl.zst` Macro Replay view, we ran automated headless browser verification against both Static Demo Mode and Live Local GRID Mode, confirming zero console errors, responsive layout across `1920×1080`, and exact Game 1 → Game 2 10-champion Fearless lockouts on real pro series.

---

## Measurable Impact

| Engineering Step | Traditional Manual Estimate | JetBrains PyCharm + AI Workflow |
| :--- | :---: | :---: |
| GRID `.jsonl.zst` schema discovery & `session_valid` edge cases | ~4–6 hours | **~15 minutes** |
| Python 3.14 zero-dependency streaming engine + HTTP API | ~1 day | **~45 minutes** |
| Dual-mode Bo3/Bo5 Fearless UI + Macro Replay + Comp Radar | ~2 days | **~1.5 hours** |
| Automated unit tests + license-leak compliance guard + visual QA | ~4 hours | **~20 minutes** |

**Takeaway**: Combining **JetBrains PyCharm**'s structured project/run/test workflow with disciplined `AGENTS.md`-grounded AI iteration turned a multi-day esports analytics platform into an inspectable, zero-dependency, license-clean tool built in a single focused sprint.
