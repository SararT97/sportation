"""CLI launcher for Sportation Match Analyzer (Browser or Native Desktop Window mode)."""

from __future__ import annotations

import argparse
import threading
import time
import webbrowser
from pathlib import Path
from typing import List, Optional

import uvicorn

from .config import AppSettings
from .server import create_app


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
    args = parser.parse_args(argv)

    settings = AppSettings.from_env(args.workspace_dir)
    settings.host = args.host
    settings.port = args.port
    fastapi_app = create_app(settings)

    browse_host = "127.0.0.1" if args.host == "0.0.0.0" else args.host
    url = f"http://{browse_host}:{args.port}"

    if args.desktop:
        try:
            import webview
        except ImportError:
            print("Note: `pywebview` is not installed (`pip install pywebview`). Opening in browser instead.")
            args.desktop = False

    if args.desktop:
        server = uvicorn.Server(
            uvicorn.Config(fastapi_app, host=args.host, port=args.port, log_level="warning")
        )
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
    uvicorn.run(fastapi_app, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
