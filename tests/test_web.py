import io
import shutil
import sys
import subprocess
import zipfile
from unittest.mock import patch

import pymupdf
import pytest
from docx import Document
from PIL import Image, ImageDraw, ImageFont

import web
from app.conversion.manager import ConversionManager

HEADERS = {"X-PDF2Word-Upload": "1"}


def pdf_bytes(pages=1, encrypted=False):
    with pymupdf.open() as doc:
        for number in range(pages):
            page = doc.new_page()
            page.insert_text((72, 72), f"Portfolio sample page {number + 1}: editable PDF to Word conversion.")
        options = dict(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="sample") if encrypted else {}
        return doc.tobytes(**options)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "JOB_ROOT", tmp_path)
    web.app.config.update(TESTING=True)
    with web.app.test_client() as client:
        yield client
    assert list(tmp_path.iterdir()) == [], "Temporary documents must be deleted on every path"


def upload(client, content=None, name="sample.pdf"):
    return client.post("/convert", data={"files": (io.BytesIO(content or pdf_bytes()), name)}, headers=HEADERS)


def test_home_health_and_headers(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Convert your documents" in response.data
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    assert client.get("/healthz").json["status"] == "ok"


def test_editable_single_and_safe_filename(client):
    response = upload(client, name="../../private.pdf")
    assert response.status_code == 200
    assert "document-1.docx" in response.headers["Content-Disposition"]
    document = Document(io.BytesIO(response.data))
    assert "Portfolio sample page 1" in "\n".join(p.text for p in document.paragraphs)


def test_embedded_wsgi_worker_interpreter(client, monkeypatch):
    monkeypatch.setenv("PDF2WORD_PYTHON", sys.executable)
    monkeypatch.setattr(sys, "executable", "/embedded/uwsgi")
    response = upload(client)
    assert response.status_code == 200
    assert "Portfolio sample" in Document(io.BytesIO(response.data)).paragraphs[0].text


def test_missing_worker_interpreter(client, monkeypatch):
    monkeypatch.setenv("PDF2WORD_PYTHON", "/missing/pdf2word-python")
    response = upload(client)
    assert response.status_code == 503


def test_batch_zip(client):
    response = client.post("/convert", data={"files": [(io.BytesIO(pdf_bytes()), "same.pdf"),
                                                        (io.BytesIO(pdf_bytes()), "same.pdf")]}, headers=HEADERS)
    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.data)) as archive:
        assert archive.namelist() == ["document-1.docx", "document-2.docx"]
        for filename in archive.namelist():
            assert "Portfolio sample" in Document(io.BytesIO(archive.read(filename))).paragraphs[0].text


@pytest.mark.parametrize("content,name", [(b"not a pdf", "bad.pdf"), (b"%PDF-1.7\nbroken", "bad.pdf"),
                                        (pdf_bytes(), "bad.exe"), (pdf_bytes(encrypted=True), "locked.pdf"),
                                        (pdf_bytes(pages=21), "long.pdf")])
def test_invalid_documents(client, content, name):
    response = upload(client, content, name)
    assert response.status_code in (400, 422)
    assert "error" in response.json


def test_size_count_and_missing_upload(client):
    assert client.post("/convert", headers=HEADERS).status_code == 400
    assert upload(client, b"%PDF-" + b"0" * (10 * 1024 * 1024)).status_code == 413
    assert client.post("/convert", data={"files": [(io.BytesIO(b"x"), f"{i}.pdf") for i in range(6)]}, headers=HEADERS).status_code == 400
    assert client.post("/convert", data=b"x" * (22 * 1024 * 1024), headers=HEADERS).status_code == 413


def test_total_size_and_pages(client):
    oversized = b"%PDF-" + b"0" * (7 * 1024 * 1024)
    response = client.post("/convert", data={"files": [(io.BytesIO(oversized), f"{i}.pdf") for i in range(3)]}, headers=HEADERS)
    assert response.status_code == 413
    response = client.post("/convert", data={"files": [(io.BytesIO(pdf_bytes(15)), f"{i}.pdf") for i in range(3)]}, headers=HEADERS)
    assert response.status_code == 422
    assert "40 pages" in response.json["error"]


def test_busy_timeout_and_header(client):
    assert client.post("/convert").status_code == 400
    web.SLOT.acquire()
    try:
        assert upload(client).status_code == 429
    finally:
        web.SLOT.release()
    with patch("web.subprocess.run", side_effect=subprocess.TimeoutExpired("worker", 90)):
        assert upload(client).status_code == 422
    # A failed request must release the slot for the next user.
    assert upload(client).status_code == 200


def test_large_page_rejected(client):
    with pymupdf.open() as doc:
        doc.new_page(width=5000, height=5000)
        content = doc.tobytes()
    assert upload(client, content).status_code == 422


def test_table_and_image_conversion(client):
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 50), "Portfolio sample with a table and a separate image for conversion.")
        for x in (72, 220, 368):
            page.draw_line((x, 100), (x, 180))
        for y in (100, 140, 180):
            page.draw_line((72, y), (368, y))
        for position, text in [((80, 125), "Feature"), ((230, 125), "Status"),
                               ((80, 165), "Conversion"), ((230, 165), "Working")]:
            page.insert_text(position, text)
        image = io.BytesIO()
        Image.new("RGB", (100, 60), "blue").save(image, format="PNG")
        page.insert_image(pymupdf.Rect(72, 250, 172, 310), stream=image.getvalue())
        content = doc.tobytes()
    response = upload(client, content)
    assert response.status_code == 200
    document = Document(io.BytesIO(response.data))
    assert document.tables[0].cell(1, 0).text == "Conversion"
    assert len(document.inline_shapes) >= 1


def test_scanned_document(client):
    image = Image.new("RGB", (1400, 600), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("DejaVuSans.ttf", 44) if __import__('sys').platform == 'linux' else ImageFont.truetype("arial.ttf", 44)
    draw.text((60, 100), "Portfolio OCR sample document", fill="black", font=font)
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_image(pymupdf.Rect(40, 80, 555, 300), stream=stream.getvalue())
        content = doc.tobytes()
    response = upload(client, content)
    assert response.status_code == 200
    document = Document(io.BytesIO(response.data))
    text = " ".join(p.text for p in document.paragraphs)
    if shutil.which("tesseract"):
        assert "Portfolio" in text, "Installed OCR must return editable text, not silently fall back"
    else:
        assert len(document.inline_shapes) == 1


def test_desktop_manager_closes_on_error(tmp_path):
    source = tmp_path / "sample.pdf"
    source.write_bytes(pdf_bytes())
    manager = ConversionManager(str(source), str(tmp_path))
    with patch("app.conversion.manager.TextExtractor.process_page", side_effect=ValueError("test")):
        with pytest.raises(ValueError):
            manager.convert()
    assert manager.doc.is_closed


def test_cancellation_and_duplicate_outputs(tmp_path):
    source = tmp_path / "sample.pdf"
    source.write_bytes(pdf_bytes())
    manager = ConversionManager(str(source), str(tmp_path))
    assert manager.convert(lambda: True) is False
    assert manager.doc.is_closed
    assert not source.with_suffix('.docx').exists()
    assert manager.convert()
    assert manager.convert()
    assert (tmp_path / 'sample (1).docx').exists()
