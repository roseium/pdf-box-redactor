# PDF Box Redactor

Local drag-to-draw PDF redaction tool built with **PDF.js**, **FastAPI**, and **PyMuPDF**. Draw boxes directly over sensitive fields in PDFs to permanently delete the underlying text glyphs and image pixels, flatten interactive form fields, and scrub metadata—while keeping all unredacted text sharp, searchable, and copyable.

## Quick Start

### Windows (No Python or Setup Required)

1. Open the [latest GitHub Release](https://github.com/roseium/pdf-box-redactor/releases/latest) *(or browse all [Releases](https://github.com/roseium/pdf-box-redactor/releases))*.
2. Under **Assets**, download **`PDFBoxRedactor.exe`** and move it to a permanent folder (such as **Documents**).
3. Double-click **`PDFBoxRedactor.exe`**.
   * If Windows SmartScreen shows *"Windows protected your PC"*, click **More info → Run anyway** (expected for unsigned apps).
   * Startup takes a few seconds while the app unpacks. Your browser opens automatically to `http://127.0.0.1:8000` (if port `8000` is busy, another free local port is selected automatically).
4. Leave the console window open while redacting PDFs, and close it when finished to stop the local server.

> **Tip:** Right-click `PDFBoxRedactor.exe` → **Show more options → Send to → Desktop (create shortcut)** for quick access.  
> **Note:** First browser load requires internet access to fetch `pdf.js` 4.8.69 from `cdn.jsdelivr.net`. Some strict corporate antivirus tools occasionally flag unsigned single-file executables—use the source install below if your laptop blocks it.

### Run from Source (Python 3.10+)

```bash
git clone [https://github.com/roseium/pdf-box-redactor.git](https://github.com/roseium/pdf-box-redactor.git)
cd pdf-box-redactor
```

* **Windows:** Double-click `run.bat` (or run `.\run.bat` in PowerShell).
* **macOS / Linux:** Run `./run.sh`.

First launch creates `.venv`, installs the app, starts the local server on `http://127.0.0.1:8000`, and opens your browser automatically.

### CLI Options

```bash
pdf-redactor --port 8080 --no-browser
```

* `--host` — Bind address (default: `127.0.0.1`)
* `--port` — Port number (default: `8000`)
* `--no-browser` — Skip auto-opening a browser tab
* `--reload` — Enable auto-reload for development

## Controls

* **Drag** on a page to draw a redaction box
* **Click** an existing box to delete it
* **`Ctrl+Z` / `Cmd+Z`** — Undo last box on the current page
* **`ArrowLeft` / `ArrowRight`** — Switch pages
* **`Esc`** — Cancel current drag
* **Stamp `[REDACTED]`** — Optional white label inside redacted boxes

## Privacy & License Notes

* **Local processing:** Uploaded PDFs are processed strictly in memory on `127.0.0.1` and never sent to any external API. First load fetches `pdf.js` 4.8.69 from `cdn.jsdelivr.net`.
* **Scanned PDFs:** Image-only scans stay non-searchable unless OCR is run after redaction.
* **License:** This project depends on **PyMuPDF (AGPL-3.0)**. Source distribution aligns with **AGPL-3.0**; proprietary network deployments require a commercial license from Artifex.
