"""Small web adapter around the original desktop conversion engine."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=21 * 1024 * 1024, MAX_FORM_PARTS=8,
                  MAX_FORM_MEMORY_SIZE=64 * 1024)
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_TOTAL_BYTES = 20 * 1024 * 1024
MAX_FILES = 5
MAX_OUTPUT_BYTES = 25 * 1024 * 1024
CONVERSION_TIMEOUT = 90
SLOT = threading.BoundedSemaphore(1)
JOB_ROOT = Path(tempfile.gettempdir()) / f"pdf2word-jobs-{getattr(os, 'getuid', lambda: 0)()}"
JOB_ROOT.mkdir(mode=0o700, exist_ok=True)
# Only application-owned, old job directories are considered. Active jobs last <=90s.
for stale in JOB_ROOT.glob("job-*"):
    if stale.is_dir() and not stale.is_symlink() and time.time() - stale.stat().st_mtime > 3600:
        shutil.rmtree(stale, ignore_errors=True)


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
        "base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
    return response


@app.errorhandler(HTTPException)
def http_error(error):
    messages = {413: "Upload too large. Use at most 10 MiB per PDF and 20 MiB per batch.",
                400: "Invalid upload request.", 404: "Page not found.", 405: "Method not allowed."}
    return jsonify(error=messages.get(error.code, error.name)), error.code


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/healthz")
def health():
    return jsonify(status="ok", ocr=bool(shutil.which("tesseract")))


@app.post("/convert")
def convert():
    # Prevent browser cross-origin forms from consuming the conversion slot.
    if request.headers.get("X-PDF2Word-Upload") != "1":
        return jsonify(error="Please upload using the PDF2Word interface."), 400
    if not SLOT.acquire(blocking=False):
        return jsonify(error="The converter is busy. Please try again shortly."), 429
    try:
        uploads = request.files.getlist("files")
        if not uploads or len(uploads) > MAX_FILES:
            return jsonify(error="Choose between 1 and 5 PDF files."), 400
        with tempfile.TemporaryDirectory(prefix="job-", dir=JOB_ROOT) as folder:
            root = Path(folder)
            total = 0
            for index, upload in enumerate(uploads):
                # Client names are never used for filesystem paths or output names.
                if not upload.filename or not upload.filename.lower().endswith(".pdf"):
                    return jsonify(error="Only PDF files are accepted."), 400
                target = root / f"document-{index + 1}.pdf"
                size = 0
                with target.open("wb") as stream:
                    while chunk := upload.stream.read(64 * 1024):
                        size += len(chunk)
                        total += len(chunk)
                        if size > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
                            return jsonify(error="Limit: 10 MiB per PDF, 20 MiB per batch."), 413
                        stream.write(chunk)
                with target.open("rb") as stream:
                    if not stream.read(1024).lstrip().startswith(b"%PDF-"):
                        return jsonify(error=f"Document {index + 1} is not a valid PDF."), 400
            # Parser and conversion work run in a disposable process with a hard timeout.
            try:
                completed = subprocess.run(
                    [os.environ.get("PDF2WORD_PYTHON", sys.executable),
                     str(Path(__file__).with_name("web_worker.py")), folder],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    timeout=CONVERSION_TIMEOUT, check=False)
            except subprocess.TimeoutExpired:
                return jsonify(error="Conversion exceeded 90 seconds. Try fewer or simpler pages."), 422
            except OSError:
                return jsonify(error="The conversion worker is unavailable. Please contact the app owner."), 503
            report = root / "result.json"
            if not report.is_file():
                return jsonify(error="Conversion exceeded available resources or could not finish."), 422
            status = json.loads(report.read_text(encoding="utf-8"))
            if completed.returncode or "error" in status:
                return jsonify(error=status.get("error", "Conversion failed.")), 422
            outputs = sorted(root.glob("*.docx"))
            if len(outputs) != len(uploads) or sum(p.stat().st_size for p in outputs) > MAX_OUTPUT_BYTES:
                return jsonify(error="Converted output exceeds the 25 MiB limit or is incomplete."), 422
            if len(outputs) == 1:
                payload = io.BytesIO(outputs[0].read_bytes())
                filename = "document-1.docx"
                mimetype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            else:
                payload = io.BytesIO()
                with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    for output in outputs:
                        archive.write(output, arcname=output.name)
                payload.seek(0)
                filename, mimetype = "pdf2word-documents.zip", "application/zip"
            # Response owns the bytes; all disk files are deleted before returning.
            return send_file(payload, mimetype=mimetype, as_attachment=True,
                             download_name=filename, max_age=0)
    finally:
        SLOT.release()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=False)
