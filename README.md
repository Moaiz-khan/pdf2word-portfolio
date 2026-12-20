# PDF2Word

Convert PDFs into editable Microsoft Word documents using a lightweight web application or the original offline desktop app. Both interfaces share the same conversion engine.

Source: [Moaiz-khan/pdf2word-portfolio](https://github.com/Moaiz-khan/pdf2word-portfolio). Public deployment verification is pending.

Verified: [Linux tests, OCR, Docker build and HTTP conversion](https://github.com/Moaiz-khan/pdf2word-portfolio/actions/runs/50610997432) all passed.

## Features

- Browser drag-and-drop and batch uploads; download one DOCX or a ZIP containing multiple documents.
- Text extraction with font size, emphasis, color, alignment and page breaks.
- Detection of ruled tables and capture of images and graphical regions.
- Automatic English OCR for scanned pages through Tesseract, with page-image fallback.
- Original desktop app with batch conversion, cancellation, output-folder selection and duplicate-name handling.
- Validated uploads, bounded conversion processes and automatic temporary-file cleanup.
- Unprivileged Docker container, Render Free configuration and GitHub Actions for Linux/container verification.

## Technology stack

| Component | Technology |
| --- | --- |
| Language | Python; 3.12 in Docker |
| Web server | Flask, Jinja2, Waitress |
| Browser | HTML, CSS, vanilla JavaScript |
| Desktop | PySide6 / Qt |
| Conversion | PyMuPDF, python-docx |
| OCR | Pillow, pytesseract, Tesseract |
| Delivery | Docker, Render Free, GitHub Actions |

## Run locally

Use Python 3.12 or newer. Local Windows testing used Python 3.14. The web server does not require Qt, Microsoft Word or Windows automation.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements-web.txt
.\venv\Scripts\python.exe server.py
```

Open [http://localhost:8000](http://localhost:8000). Stop with Ctrl+C. On Linux/macOS, substitute `venv/bin/python` for `.\venv\Scripts\python.exe`.

To run the original desktop application instead:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe main.py
```

Windows users can also launch `start.bat`. Add PDFs, select an output folder and click **Convert All**. Desktop processing is offline and is not restricted by the web demo's batch limits. Existing output filenames receive a numbered suffix.

## OCR requirements

Docker includes Tesseract and English language data. On Debian/Ubuntu, install them with `sudo apt-get install tesseract-ocr tesseract-ocr-eng`. On Windows, install [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) when OCR is needed. The converter checks PATH and common Windows locations. Set `TESSERACT_CMD` to the executable path for other installations. `/healthz` reports whether Tesseract is available on the web server's PATH.

Without Tesseract, digital PDFs still convert and scanned pages are embedded as images.

## Docker

```bash
docker build -t pdf2word .
docker run --rm -p 8000:8000 pdf2word
```

The container runs as an unprivileged user. `PORT` defaults to `8000`. `OMP_THREAD_LIMIT=1` bounds Tesseract parallelism.

## Web limits and safe handling

| Limit | Value |
| --- | --- |
| Files per request | 1–5 PDFs |
| File size | 10 MiB each; 20 MiB combined |
| HTTP request size | 21 MiB including multipart overhead |
| Pages | 20 per PDF; 40 combined |
| Render size | 20 million pixels at 300 DPI; dimensions at most 2,000 PDF points |
| Conversion timeout | 90 seconds per batch |
| OCR timeout | 20 seconds per page |
| Output | 25 MiB combined |
| Concurrency | One conversion; busy requests receive HTTP 429 |
| Linux conversion process | 384 MiB address space; 75-second soft CPU limit; 25 MiB per output file |

The server uses private temporary directories and generated filenames. Upload names never become server paths. Extension, signature, PDF validity, encryption status, page count and dimensions are validated. Password-protected PDFs are rejected without attempting password recovery.

Download bytes are loaded into memory and disk files are removed before the response returns, including on validation failures and timeouts. Forced process/container termination can interrupt cleanup; application startup removes abandoned application jobs older than one hour. Render's ephemeral disk is reset on restart/redeploy.

No documents are saved to a database or sent to third-party conversion APIs. No analytics, API keys or paid services are required. Files are uploaded to the host, whose infrastructure may handle request metadata; avoid confidential files in a public portfolio demo.

This is a light-traffic demo with resource limits, without user accounts, per-user quotas or distributed abuse protection. Run one Waitress process to maintain the global conversion limit.

## Free deployment

**No payment card:** the owner's Render account requested card verification, so deployment is moving to [PythonAnywhere Beginner](https://www.pythonanywhere.com/registration/register/beginner/). Follow [the no-card WSGI setup](docs/PYTHONANYWHERE.md). Public deployment and host-specific conversion/OCR verification remain pending. Docker/Render configuration below remains available for compatible accounts.

Use **Render → Web Service → Docker → Free**. [render.yaml](render.yaml) specifies `plan: free`, Docker and `/healthz`. Follow [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for authentication, deployment and real HTTP verification.

Do not add a payment method, enable paid features or create paid databases/storage. If account verification requires a card, stop rather than enabling billing.

[Render Free](https://render.com/docs/free) sleeps after 15 idle minutes, takes roughly one minute to wake, shares 750 runtime hours per workspace per month, and uses ephemeral storage. Build and bandwidth quotas apply. Without a payment method, excess usage suspends services/builds. Free hosting has no production availability guarantee; check current dashboard allowances before deploying.

## Tests

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m pytest -q
.\venv\Scripts\python.exe scripts/smoke_test.py http://localhost:8000
```

The smoke test generates a real PDF, uploads it over HTTP, opens the downloaded DOCX and verifies editable text. Use the deployed HTTPS URL to verify production. Only synthetic sample text is sent.

Tests cover text, tables, images, scans, batches, invalid/protected files, traversal filenames, size/page limits, busy requests, timeout cleanup, desktop cancellation and duplicate naming. CI installs Tesseract on Linux/Python 3.12, runs tests, builds Docker and verifies conversion over HTTP. See [docs/VERIFICATION.md](docs/VERIFICATION.md) for completed checks and pending deployment work.

## Project structure

```text
main.py                 Original desktop entry point
server.py               Production web entry point
web.py                  Upload routes and download packaging
web_worker.py           Bounded validation and conversion process
app/conversion/         Shared conversion engine
app/ui/                 Desktop widgets and styles
app/workers/            Desktop conversion thread
templates/  static/     Web interface
tests/                  Functional and safety tests
scripts/smoke_test.py   Real HTTP conversion verification
Dockerfile  render.yaml Deployment configuration
```

## Conversion limitations

PDF uses fixed coordinates while Word reflows content. Multi-column layouts, mixed page sizes, handwriting, borderless tables and overlapping text may need manual editing. Graphical regions may become images rather than editable objects. OCR currently uses English. Large documents rejected by the web demo can still be processed locally.

## Portfolio description

**PDF2Word is a Python document-conversion application with web and desktop interfaces. It transforms digital and scanned PDFs into Word documents using text extraction, table detection, graphical-region capture and automatic OCR. The web service adds bounded conversion processes, validated batch uploads and temporary-file cleanup, packaged in an unprivileged Docker container with automated Linux tests for free hosting.**

## Licensing

The owner has not selected a project license. Review dependency licenses, including [PyMuPDF's terms](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright), before redistribution or selecting a project license.
