# RFQ Box Redactor

Local drag-to-draw PDF redaction tool built with **PDF.js**, **FastAPI**, and **PyMuPDF**. Draw boxes directly over sensitive fields in RFQ PDFs to permanently delete the underlying text glyphs and image pixels, flatten interactive form fields, and scrub metadata—while keeping all unredacted text sharp, searchable, and copyable.

## Quick Start (Clone & Run)

```bash
git clone [https://github.com/roseium/rfq-box-redactor.git](https://github.com/roseium/rfq-box-redactor.git)
cd rfq-box-redactor
```

* **Windows:** Double-click `run.bat` (or run `.\run.bat` in PowerShell).
* **macOS / Linux:** Run `./run.sh`.

First launch creates `.venv`, installs the app, starts the local server on `http://127.0.0.1:8000`, and opens your browser automatically.

## Direct Pip Install

```bash
pip install git+[https://github.com/roseium/rfq-box-redactor.git](https://github.com/roseium/rfq-box-redactor.git)
rfq-redactor
```

### CLI Options

```bash
rfq-redactor --port 8080 --no-browser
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

## Synthetic Test PDF

```bash
pip install -e ".[dev]"
python scripts/make_test_rfq.py
```

This creates a fake `sample_rfq.pdf` (git-ignored) so you can verify deletion and copy-paste behavior without touching real documents.

## Privacy & License Notes

* **Local processing:** Uploaded PDFs are processed strictly in memory on `127.0.0.1` and never sent to any external API. First load fetches `pdf.js` 4.8.69 from `cdn.jsdelivr.net`.
* **Scanned PDFs:** Image-only scans stay non-searchable unless OCR is run after redaction.
* **License:** This project depends on **PyMuPDF (AGPL-3.0)**. Source distribution aligns with **AGPL-3.0**; proprietary network deployments require a commercial license from Artifex.
