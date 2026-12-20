# PDF2Word

Convert PDFs into editable Microsoft Word documents directly in your browser, with the original desktop app and optional Python server also available. The interfaces reuse the original text extraction, table detection and Word-writing modules.

**Live app:** [moaiz-khan.github.io/pdf2word-portfolio](https://moaiz-khan.github.io/pdf2word-portfolio/)

**Source:** [Moaiz-khan/pdf2word-portfolio](https://github.com/Moaiz-khan/pdf2word-portfolio)

The primary portfolio deployment is a **GitHub Pages static site**: no payment card, Python backend, account signup for visitors or monthly renewal button. Documents are processed locally with WebAssembly. The live site passed real PDF conversion, table/image extraction, English OCR, batch ZIP, validation, cancellation and no-upload network checks.

Verified: [browser tests and GitHub Pages deployment](https://github.com/Moaiz-khan/pdf2word-portfolio/actions/runs/50613897409) passed, followed by the full integration suite against the public HTTPS URL.

Verified for the optional server: [Linux tests, OCR, Docker build and HTTP conversion](https://github.com/Moaiz-khan/pdf2word-portfolio/actions/runs/50611885836) all passed.

## Features

- Browser drag-and-drop and batch selection; download one DOCX or a ZIP containing multiple documents.
- Text extraction with font size, emphasis, color, alignment and page breaks.
- Detection of ruled tables and capture of images and graphical regions.
- Automatic English OCR through Tesseract.js in the browser, or Tesseract on the desktop/server, with page-image fallback.
- Original desktop app with batch conversion, cancellation, output-folder selection and duplicate-name handling.
- Static site: no document uploads, a disposable conversion worker, file/page limits and cancellation.
- Optional server: validated uploads, bounded processes and automatic temporary-file cleanup.
- GitHub Pages deployment with real browser integration tests; optional Docker and WSGI configurations are retained.

## Technology stack

| Component | Technology |
| --- | --- |
| Language | Python; 3.13 in Pyodide, 3.12 in Docker |
| Browser | HTML, CSS, JavaScript, Web Workers, Pyodide 0.28.3 / WebAssembly |
| Optional web server | Flask, Jinja2, Waitress |
| Desktop | PySide6 / Qt |
| Conversion | PyMuPDF 1.26.3 in browser / 1.28.2 native, python-docx 1.2.0, Pillow, lxml |
| OCR | Tesseract.js 6.0.1 in browser; pytesseract / Tesseract for native apps |
| Delivery | GitHub Pages, GitHub Actions; optional Docker / WSGI |

## Run locally

To build and serve the browser-only version:

```powershell
python scripts/build_pages.py
python -m http.server 8765 --directory .local/pages-site
```

Open [http://localhost:8765](http://localhost:8765). Building needs network access to fetch pinned open-source runtimes. The generated site is about 63 MiB; visitors download only the engine assets they use. All runtime assets are served from the site's own origin. No visitor requests to external CDNs or conversion APIs are required.

For the optional Python web server:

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

**GitHub Pages:** English OCR is bundled as Tesseract.js and runs locally; no Tesseract installation is required on the visitor's computer.

**Desktop / Python server:**

Docker includes Tesseract and English language data. On Debian/Ubuntu, install them with `sudo apt-get install tesseract-ocr tesseract-ocr-eng`. On Windows, install [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) when OCR is needed. The converter checks PATH and common Windows locations. Set `TESSERACT_CMD` to the executable path for other installations. `/healthz` reports whether Tesseract is available on the web server's PATH.

Without Tesseract, digital PDFs still convert and scanned pages are embedded as images.

## Docker

```bash
docker build -t pdf2word .
docker run --rm -p 8000:8000 pdf2word
```

The container runs as an unprivileged user. `PORT` defaults to `8000`. `OMP_THREAD_LIMIT=1` bounds Tesseract parallelism.

## Browser limits and privacy

The static app accepts up to five PDFs, 10 MiB each / 20 MiB combined, 20 pages each / 40 combined, and 25 MiB output. Password-protected and malformed PDFs are rejected. It bounds page raster dimensions, allows up to 180 seconds for engine startup and 90 seconds for conversion, and limits each browser OCR operation to 30 seconds before falling back to an image. Limits are deliberately conservative for a portfolio demo; actual memory availability depends on the visitor's device.

Files are read directly from the browser's file picker, never uploaded. Only generated filenames are used in the in-memory Python filesystem. Job files are removed in `finally`, and the Web Worker plus OCR worker are terminated after completion, cancellation, errors or timeouts. The selected local File objects and output download remain available until cleared or the page is closed; Clear files revokes the download URL. HTTP cache may retain engine assets, not document contents. No document data is stored in IndexedDB, localStorage or a backend. GitHub still receives ordinary static-site request metadata.

A current desktop browser with WebAssembly and Web Worker support is recommended. The initial engine download is substantial; repeated conversions can use browser HTTP cache. PyMuPDF's browser build is experimental and pinned independently of the native version. The original native application remains available for large documents or browser incompatibilities.

## Optional server limits and safe handling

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

**Primary: GitHub Pages.** The public repository builds `.local/pages-site`, tests real conversions in headless Chromium, then deploys only that static artifact. See [docs/GITHUB_PAGES.md](docs/GITHUB_PAGES.md). No backend, payment details or monthly renewal is needed. GitHub Pages is free for public repositories under GitHub Free, with provider usage limits and no guarantee of perpetual availability. [Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) include a 1 GiB published-site cap and soft 100 GiB/month bandwidth allowance.

Hugging Face Static Spaces can host this same generated artifact for free. Its Docker/Gradio compute plans differ; do not assume they meet a zero-payment requirement. GitHub Pages is used here because the public repository and owner authentication are already configured.

Optional native-server deployment files are retained: [PythonAnywhere](docs/PYTHONANYWHERE.md) requires periodically extending its free web app; [Render](docs/DEPLOYMENT.md) requested card verification for the owner. Neither is used as the primary deployment. Do not add billing details or paid resources.

## Tests

Browser integration tests require Playwright and an installed Chromium:

```powershell
python -m pip install -r requirements-web.txt playwright==1.66.1
python -m playwright install chromium
python scripts/build_pages.py
# In a separate terminal, run the static server shown above.
python scripts/test_pages.py http://localhost:8765/
```

They verify editable DOCX text, tables, images, English OCR, ZIP batches, invalid/protected PDFs, size/page limits, cancellation, mobile layout and that all network requests are same-origin GETs. Run the same script against the public Pages URL to verify deployment.

For the optional server:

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
pages/                  Browser-only UI, Web Worker and Python adapter
scripts/build_pages.py  Build self-contained static assets
scripts/test_pages.py   Browser conversion / privacy integration tests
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

**PDF2Word converts digital and scanned PDFs into editable Word documents using Python and WebAssembly. Its browser app reuses the original extraction and document-generation code, adds local English OCR, and processes files without uploading them. Hosted on GitHub Pages, it demonstrates batch conversion, resource limits, worker cleanup and automated browser testing, alongside the original offline desktop application and optional Python backend.**

## Licensing

The owner has not selected a project license. Review dependency licenses, including [PyMuPDF's terms](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright), before redistribution or selecting a project license.
