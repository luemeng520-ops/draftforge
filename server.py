#!/usr/bin/env python3
"""DraftForge local HTTP server bridging Python 3.14 GRID zstd streaming with the docs/ UI.

Usage:
    python server.py --port 8790 --data-dir ../stl-hackathon-2026-grid-starter
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from grid_engine import (
    GridRepositoryIndex,
    recommend_next_draft_action,
    resolve_default_data_dir,
)

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
DOCS_DIR = ROOT / "docs"


class DraftForgeServer(ThreadingHTTPServer):
    def __init__(self, addr: tuple[str, int], data_dir: Path):
        super().__init__(addr, DraftForgeHandler)
        self.data_dir = data_dir
        self.grid_index: GridRepositoryIndex | None = None
        self.grid_error: str | None = None
        self._macro_cache: dict[str, dict] = {}
        try:
            self.grid_index = GridRepositoryIndex.load(data_dir)
            print(
                f"[DraftForge] Live GRID index ready: {len(self.grid_index.teams)} LoL teams, "
                f"{len(self.grid_index.series_index)} series ({len(self.grid_index.available_zst_series)} local .zst feeds)"
            )
        except Exception as exc:
            self.grid_error = str(exc)
            print(f"[DraftForge] Running in Static/Synthetic fallback mode (GRID dir unavailable: {exc})")


class DraftForgeHandler(BaseHTTPRequestHandler):
    server: DraftForgeServer

    def log_message(self, fmt: str, *args) -> None:  # keep console clean
        pass

    def _send_json(self, data: dict, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_file(self, path: Path) -> None:
        if not path.is_file():
            self._send_json({"error": "Not found"}, status=404)
            return
        ctype, _ = mimetypes.guess_type(str(path))
        if path.suffix == ".js":
            ctype = "application/javascript; charset=utf-8"
        elif path.suffix == ".css":
            ctype = "text/css; charset=utf-8"
        elif path.suffix == ".html":
            ctype = "text/html; charset=utf-8"
        raw = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/api/status":
            idx = self.server.grid_index
            self._send_json({
                "ok": True,
                "mode": "LIVE_GRID_LOCAL" if idx else "SYNTHETIC_DEMO",
                "teamsCount": len(idx.list_teams()) if idx else 0,
                "seriesCount": len(idx.series_index) if idx else 0,
                "localFeedsCount": len(idx.available_zst_series) if idx else 0,
                "dataDirConfigured": str(self.server.data_dir.name),
                "error": self.server.grid_error,
            })
            return

        if path == "/api/teams":
            idx = self.server.grid_index
            if not idx:
                self._send_json({"ok": False, "teams": [], "error": self.server.grid_error}, status=200)
                return
            self._send_json({"ok": True, "mode": "LIVE_GRID_LOCAL", "teams": idx.list_teams()})
            return

        if path == "/api/scout":
            idx = self.server.grid_index
            if not idx:
                self._send_json({"ok": False, "error": "GRID data directory not mounted locally"}, status=404)
                return
            tid = (qs.get("team_id") or [""])[0]
            if not tid:
                self._send_json({"ok": False, "error": "Missing team_id"}, status=400)
                return
            try:
                self._send_json({"ok": True, "report": idx.build_team_scouting_report(tid)})
            except KeyError as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=404)
            return

        if path.startswith("/api/series/") and path.endswith("/macro"):
            idx = self.server.grid_index
            if not idx:
                self._send_json({"ok": False, "error": "GRID data directory not mounted locally"}, status=404)
                return
            sid = path[len("/api/series/") : -len("/macro")].strip("/")
            try:
                if sid not in self.server._macro_cache:
                    self.server._macro_cache[sid] = idx.stream_series_macro(sid)
                self._send_json({"ok": True, "series": self.server._macro_cache[sid]})
            except (KeyError, FileNotFoundError, ValueError) as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=404)
            return

        # Serve static frontend from docs/
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        candidate = (DOCS_DIR / rel).resolve()
        if not str(candidate).startswith(str(DOCS_DIR.resolve())):
            self._send_json({"error": "Forbidden"}, status=HTTPStatus.FORBIDDEN)
            return
        self._send_file(candidate)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/recommend-draft":
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(min(length, 256_000))
            try:
                payload = json.loads(body.decode("utf-8"))
                self._send_json({"ok": True, "result": recommend_next_draft_action(payload)})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return
        self._send_json({"error": "Not found"}, status=404)


def main() -> None:
    ap = argparse.ArgumentParser(description="DraftForge local coaching & GRID server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--data-dir", default=None, help="Path to external stl-hackathon-2026-grid-starter")
    args = ap.parse_args()

    data_dir = Path(args.data_dir).expanduser().resolve() if args.data_dir else resolve_default_data_dir()
    srv = DraftForgeServer((args.host, args.port), data_dir)
    print(f"[DraftForge] Listening on http://{args.host}:{args.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[DraftForge] Shutting down cleanly.")
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
