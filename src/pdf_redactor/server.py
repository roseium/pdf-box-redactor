from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
import sys
import importlib.metadata
import sys
from fastapi.responses import PlainTextResponse, Response

import pymupdf
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="PDF Box Redactor")
MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB
SOURCE_URL = "https://github.com/roseium/pdf-box-redactor"

def _read_license_text() -> str:
    candidates: list[Path] = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "LICENSE")
    candidates.append(Path(__file__).resolve().parents[2] / "LICENSE")
    for path in candidates:
        if path.is_file():
            return path.read_text(encoding="utf-8")

    # Fallback for non-editable wheel installs (e.g., `pip install .` in CI)
    try:
        dist = importlib.metadata.distribution("pdf-box-redactor")
        for f in dist.files or ():
            if f.name.upper() == "LICENSE" and f.parts and f.parts[0].endswith(".dist-info"):
                p = Path(dist.locate_file(f))
                if p.is_file():
                    return p.read_text(encoding="utf-8")
    except importlib.metadata.PackageNotFoundError:
        pass

    return (
        "PDF Box Redactor is licensed under the GNU Affero General Public License v3.0 (AGPL-3.0-only).\n"
        f"Source code: {SOURCE_URL}\n"
        f"License file: {SOURCE_URL}/blob/main/LICENSE\n"
    )

@app.get("/license", response_class=PlainTextResponse)
async def license_text() -> str:
    return _read_license_text()

def _static_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidate = Path(sys._MEIPASS) / "pdf_redactor" / "static"
        if candidate.is_dir():
            return candidate
    return Path(__file__).resolve().parent / "static"

STATIC_DIR = _static_dir()

def _safe_output_filename(original: str) -> str:
    stem = Path(original).stem
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-") or "document"
    return f"redacted_{safe}.pdf"


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/redact")
async def redact_pdf(
    file: UploadFile = File(...),
    boxes_json: str = Form(...),
    stamp_label: bool = Form(False),
) -> Response:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    try:
        boxes = json.loads(boxes_json)
        if not isinstance(boxes, list) or not boxes:
            raise ValueError("boxes_json must be a non-empty list.")
    except (json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid boxes_json: {exc}")

    raw_bytes = await file.read()
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="PDF exceeds the 50 MB size limit.")
    if b"%PDF-" not in raw_bytes[:1024]:
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid PDF.")

    try:
        doc = pymupdf.open(stream=raw_bytes, filetype="pdf")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not open PDF: {exc}")

    try:
        if doc.needs_pass:
            raise HTTPException(
                status_code=400,
                detail="Password-protected PDFs are not supported.",
            )

        # Flatten interactive form fields and annotations before redacting
        doc.bake()

        boxes_by_page: dict[int, list[tuple[float, float, float, float]]] = defaultdict(list)
        for b in boxes:
            try:
                page_idx = int(b["page"])
                x0 = max(0.0, min(1.0, float(b["x0"])))
                y0 = max(0.0, min(1.0, float(b["y0"])))
                x1 = max(0.0, min(1.0, float(b["x1"])))
                y1 = max(0.0, min(1.0, float(b["y1"])))
            except (KeyError, TypeError, ValueError):
                raise HTTPException(
                    status_code=400,
                    detail="Each box must include numeric page, x0, y0, x1, and y1 fields.",
                )

            if page_idx < 0 or page_idx >= len(doc):
                raise HTTPException(status_code=400, detail=f"Invalid page index: {page_idx}")
            if x1 <= x0 or y1 <= y0:
                continue

            boxes_by_page[page_idx].append((x0, y0, x1, y1))

        if not boxes_by_page:
            raise HTTPException(status_code=400, detail="No valid redaction boxes provided.")

        applied_rects: list[tuple[int, pymupdf.Rect]] = []
        chars_before = 0

        for page_idx, norm_boxes in boxes_by_page.items():
            page = doc[page_idx]
            # Normalize rotated pages so visual 0..1 coordinates match PDF coordinates
            if page.rotation and hasattr(page, "remove_rotation"):
                page.remove_rotation()

            r = page.rect
            for x0, y0, x1, y1 in norm_boxes:
                rect = pymupdf.Rect(
                    r.x0 + x0 * r.width,
                    r.y0 + y0 * r.height,
                    r.x0 + x1 * r.width,
                    r.y0 + y1 * r.height,
                )
                chars_before += len("".join(page.get_text("text", clip=rect).split()))
                page.add_redact_annot(rect, fill=(0, 0, 0))
                applied_rects.append((page_idx, rect))

            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_PIXELS)

        # Verify zero recoverable text inside every redacted box before optional labeling
        chars_after = 0
        for page_idx, rect in applied_rects:
            chars_after += len("".join(doc[page_idx].get_text("text", clip=rect).split()))

        if stamp_label:
            for page_idx, rect in applied_rects:
                if rect.width >= 36 and rect.height >= 10:
                    fontsize = max(5.0, min(9.0, rect.height * 0.6))
                    doc[page_idx].insert_textbox(
                        rect,
                        "[REDACTED]",
                        fontsize=fontsize,
                        fontname="helv",
                        color=(1, 1, 1),
                        align=pymupdf.TEXT_ALIGN_CENTER,
                    )

        doc.scrub(
            metadata=True,
            xml_metadata=True,
            attached_files=True,
            embedded_files=True,
            thumbnails=True,
            reset_fields=True,
        )

        out_bytes = doc.tobytes(garbage=4, deflate=True)
    finally:
        doc.close()

    # Final check on serialized metadata (skip structural keys like "format" and "encryption")
    verify_doc = pymupdf.open(stream=out_bytes, filetype="pdf")
    try:
        meta = verify_doc.metadata or {}
        metadata_scrubbed = not any(
            str(v).strip()
            for k, v in meta.items()
            if k not in {"format", "encryption"} and v is not None
        )
    finally:
        verify_doc.close()

    out_name = _safe_output_filename(file.filename)
    return Response(
        content=out_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{out_name}"',
            "X-Boxes-Applied": str(len(applied_rects)),
            "X-Chars-Before": str(chars_before),
            "X-Chars-After": str(chars_after),
            "X-Metadata-Scrubbed": "true" if metadata_scrubbed else "false",
        },
    )


# Mount static frontend AFTER API routes so /health and /redact are never shadowed
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
