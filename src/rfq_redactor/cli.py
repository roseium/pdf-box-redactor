from __future__ import annotations

import argparse
import threading
import time
import urllib.error
import urllib.request
import webbrowser

import uvicorn


def _wait_and_open_browser(url: str, health_url: str, timeout_s: float = 15.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(health_url, timeout=0.5) as resp:
                if resp.status == 200:
                    webbrowser.open(url)
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.2)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="rfq-redactor",
        description="Launch the local RFQ PDF Box Redactor web app.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port number (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the browser automatically")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    args = parser.parse_args()

    browser_host = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    url = f"http://{browser_host}:{args.port}"
    print(f"Starting RFQ Box Redactor at {url} (press Ctrl+C to stop)")

    if not args.no_browser:
        threading.Thread(
            target=_wait_and_open_browser,
            args=(url, f"{url}/health"),
            daemon=True,
        ).start()

    uvicorn.run(
        "rfq_redactor.server:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
