from __future__ import annotations

import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser

import uvicorn

from pdf_redactor.server import app
from pdf_redactor import __version__


def _pick_port(preferred: int = 8000) -> int:
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return sock.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError("Could not find a free local port.")


def _open_when_ready(url: str, timeout_s: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=0.5) as resp:
                if resp.status == 200:
                    webbrowser.open(url)
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.2)


def main() -> None:
    port = _pick_port(8000)
    url = f"http://127.0.0.1:{port}"
    print(f"PDF Box Redactor v{__version__}")
    print("License: AGPL-3.0-only (uses PyMuPDF)")
    print("Source:  https://github.com/roseium/pdf-box-redactor")
    print(f"App:     {url}")
    print(f"License text: {url}/license")
    print("Leave this window open while using the app. Close it to stop.")
    if port != 8000:
        print(f"(Port 8000 was already in use, so port {port} was selected.)")

    threading.Thread(target=_open_when_ready, args=(url,), daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        print(f"\nERROR: {exc}")
        if getattr(sys, "frozen", False):
            input("Press Enter to close...")
        raise
