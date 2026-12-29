from __future__ import annotations

import json

import pymupdf
from fastapi.testclient import TestClient

from pdf_redactor.server import app

client = TestClient(app)

SECRET_LINE = "SECRET_EMAIL: alice@example.com"
KEEP_LINE = "KEEP_SKU: SKU-104 | 50 EA | ISO 9001"


def _make_sample_pdf_and_box() -> tuple[bytes, dict[str, float | int]]:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((50, 100), SECRET_LINE, fontsize=11)
    page.insert_text((50, 150), KEEP_LINE, fontsize=11)
    doc.set_metadata({"author": "Secret Author", "title": "Confidential Document"})

    hits = page.search_for(SECRET_LINE)
    assert hits, "Failed to locate secret line in generated PDF"
    rect = pymupdf.Rect(hits[0])
    for hit in hits[1:]:
        rect |= hit

    r = page.rect
    box = {
        "page": 0,
        "x0": max(0.0, (rect.x0 - r.x0) / r.width),
        "y0": max(0.0, (rect.y0 - r.y0) / r.height),
        "x1": min(1.0, (rect.x1 - r.x0) / r.width),
        "y1": min(1.0, (rect.y1 - r.y0) / r.height),
    }

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes, box


def test_health_and_static_ui() -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    home = client.get("/")
    assert home.status_code == 200
    assert "PDF Box Redactor" in home.text


def test_redact_removes_text_and_metadata_preserves_other_text() -> None:
    pdf_bytes, box = _make_sample_pdf_and_box()

    resp = client.post(
        "/redact",
        files={"file": ("My Doc #1.pdf", pdf_bytes, "application/pdf")},
        data={"boxes_json": json.dumps([box]), "stamp_label": "false"},
    )

    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.headers["content-disposition"] == 'attachment; filename="redacted_My_Doc_1.pdf"'
    assert resp.headers["x-boxes-applied"] == "1"
    assert int(resp.headers["x-chars-before"]) > 0
    assert resp.headers["x-chars-after"] == "0"
    assert resp.headers["x-metadata-scrubbed"] == "true"

    out_doc = pymupdf.open(stream=resp.content, filetype="pdf")
    try:
        full_text = "\n".join(p.get_text() for p in out_doc)
        assert "alice@example.com" not in full_text
        assert "SECRET_EMAIL" not in full_text
        assert "SKU-104" in full_text
        meta = out_doc.metadata or {}
        assert not any(
            str(v).strip()
            for k, v in meta.items()
            if k not in {"format", "encryption"} and v is not None
        )
    finally:
        out_doc.close()


def test_redact_with_stamp_label() -> None:
    pdf_bytes, box = _make_sample_pdf_and_box()

    resp = client.post(
        "/redact",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        data={"boxes_json": json.dumps([box]), "stamp_label": "true"},
    )

    assert resp.status_code == 200
    assert resp.headers["x-chars-after"] == "0"

    out_doc = pymupdf.open(stream=resp.content, filetype="pdf")
    try:
        full_text = "\n".join(p.get_text() for p in out_doc)
        assert "alice@example.com" not in full_text
        assert "SKU-104" in full_text
    finally:
        out_doc.close()


def test_redact_rejects_invalid_inputs() -> None:
    pdf_bytes, _ = _make_sample_pdf_and_box()

    resp = client.post(
        "/redact",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        data={"boxes_json": json.dumps([{"page": 0, "x0": 0.1, "y0": 0.1, "x1": 0.2, "y1": 0.2}])},
    )
    assert resp.status_code == 400

    resp = client.post(
        "/redact",
        files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
        data={"boxes_json": json.dumps([{"page": 0, "x0": 0.1, "y0": 0.1, "x1": 0.2, "y1": 0.2}])},
    )
    assert resp.status_code == 400

    resp = client.post(
        "/redact",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        data={"boxes_json": "[]"},
    )
    assert resp.status_code == 400

    resp = client.post(
        "/redact",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        data={"boxes_json": json.dumps([{"page": 99, "x0": 0.1, "y0": 0.1, "x1": 0.2, "y1": 0.2}])},
    )
    assert resp.status_code == 400

def test_license_endpoint_and_ui_notice() -> None:
    lic = client.get("/license")
    assert lic.status_code == 200
    assert "GNU AFFERO GENERAL PUBLIC LICENSE" in lic.text or "AGPL-3.0-only" in lic.text

    home = client.get("/")
    assert home.status_code == 200
    assert 'href="/license"' in home.text
    assert "https://github.com/roseium/pdf-box-redactor" in home.text
    assert "AGPL-3.0" in home.text
