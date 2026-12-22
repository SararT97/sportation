"""CLI launcher for Sportation Match Analyzer (Single-Instance Browser or Desktop Window mode)."""

from __future__ import annotations

import argparse
import json
import socket
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any, Dict, List, Optional

import uvicorn

from .config import AppSettings
from .server import create_app


def _find_available_port(host: str, preferred_port: int, max_tries: int = 20) -> int:
    """Return `preferred_port` if free, otherwise scan upward for an open port."""
    bind_host = "127.0.0.1" if host == "0.0.0.0" else host
    for candidate in range(preferred_port, preferred_port + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((bind_host, candidate))
                return candidate
            except OSError:
                continue
    return preferred_port


def _probe_running_sportation(host: str, port: int, timeout: float = 1.0) -> Optional[Dict[str, Any]]:
    """Return health JSON if a Sportation Match Analyzer server is already listening on `host:port`."""
    url = f"http://{host}:{port}/api/health"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, dict) and data.get("status") == "ok" and data.get("app") == "sportation":
                return data
    except Exception:
        return None
    return None


def _request_shutdown(host: str, port: int, wait_sec: float = 4.5) -> bool:
    """Ask a running local Sportation server to shut down gracefully and wait for port release."""
    url = f"http://{host}:{port}/api/system/shutdown"
    try:
        req = urllib.request.Request(url, data=b"{}", method="POST", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=2.0):
            pass
    except Exception:
        return False

    deadline = time.perf_counter() + wait_sec
    while time.perf_counter() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((host, port))
                return True
            except OSError:
                time.sleep(0.15)
    return False


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sportation-app",
        description="Launch the Sportation Match Analyzer (Local Web or Desktop Window).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (use 0.0.0.0 for club LAN access).")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000).")
    parser.add_argument("--workspace-dir", type=Path, default=None, help="Custom local workspace folder.")
    parser.add_argument(
        "--desktop",
        action="store_true",
        help="Open inside a native desktop window (requires optional `pywebview`).",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not automatically open the browser on startup.",
    )
    parser.add_argument(
        "--restart",
        action="store_true",
        help="Gracefully stop any existing Sportation server on this port before starting.",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Exit 0 if Sportation is already running (opening browser unless --no-browser), else exit 10.",
    )
    args = parser.parse_args(argv)

    browse_host = "127.0.0.1" if args.host == "0.0.0.0" else args.host
    existing = _probe_running_sportation(browse_host, args.port)

    if args.check_only:
        if existing is not None:
            url = f"http://{browse_host}:{args.port}"
            print(f"Sportation Match Analyzer is already running at {url} — opening browser tab.")
            if not args.no_browser:
                webbrowser.open(url)
            return 0
        return 10

    if existing is not None:
        if args.restart:
            print(f"Stopping previous Sportation server (PID {existing.get('pid')}) on port {args.port}...")
            _request_shutdown(browse_host, args.port)
        else:
            url = f"http://{browse_host}:{args.port}"
            print(f"Sportation Match Analyzer is already running at {url} — opening browser tab.")
            if not args.no_browser:
                webbrowser.open(url)
            return 0

    chosen_port = _find_available_port(args.host, args.port)
    if chosen_port != args.port:
        print(f"Port {args.port} is busy; switching automatically to port {chosen_port}.")

    settings = AppSettings.from_env(args.workspace_dir)
    settings.host = args.host
    settings.port = chosen_port
    fastapi_app = create_app(settings)

    url = f"http://{browse_host}:{chosen_port}"

    if args.desktop:
        try:
            import webview
        except ImportError:
            print("Note: `pywebview` is not installed (`pip install pywebview`). Opening in browser instead.")
            args.desktop = False

    server = uvicorn.Server(
        uvicorn.Config(
            fastapi_app,
            host=args.host,
            port=chosen_port,
            log_level="warning" if args.desktop else "info",
        )
    )
    fastapi_app.state.uvicorn_server = server

    if args.desktop:
        t = threading.Thread(target=server.run, daemon=True)
        t.start()
        time.sleep(0.8)
        import webview

        webview.create_window("Sportation — Match Analyzer", url, width=1440, height=920, min_size=(1024, 680))
        webview.start()
        server.should_exit = True
        return 0

    if not args.no_browser:
        def _open() -> None:
            time.sleep(1.0)
            webbrowser.open(url)

        threading.Thread(target=_open, daemon=True).start()

    print(f"Sportation Match Analyzer running at {url}")
    server.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
