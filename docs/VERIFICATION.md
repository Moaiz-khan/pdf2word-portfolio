# Verification record

## Completed locally

- Inspected the original source, launcher, dependencies and conversion workflow. It is a PySide6 desktop application with a reusable Python conversion engine, not a web server.
- Launched the original Qt window successfully on Windows/Python 3.14.
- Converted a generated PDF with the original engine and verified editable text in the DOCX.
- Ran `python -m pytest -q`: **16 passed in 9.26 seconds**.
- Ran the real HTTP smoke test against the Waitress server at `http://localhost:8000`: health check passed; generated PDF uploaded; DOCX downloaded; editable text verified.
- `python -m pip check`: no broken requirements.
- Browser page loaded and its rendered layout/accessibility structure were inspected. The later browser file-chooser automation stalled; an end-to-end browser upload is not claimed.
- Source pattern scan found no matching API keys, private keys or non-test credential assignments. This is a heuristic scan, not a guarantee that arbitrary sensitive content cannot exist.
- Excluded the existing local DOCX, virtual environment, caches and generated files from Git and the deployment image.

## Fixes

- Added the missing `sys` import used by Linux/macOS desktop folder opening.
- Switched the text extractor to the supported `pymupdf` import.
- Fixed table intersection testing that mutated a text block rectangle while checking table overlap.
- Ensured PDF handles close even when conversion raises an exception.
- Added PATH/common Windows Tesseract discovery and a per-page OCR timeout.
- Added independent Linux deployment dependencies without PySide6.
- Added bounded web conversion, resource/page/upload limits and temporary cleanup.

## Verified on GitHub Actions

- The public GitHub repository [Moaiz-khan/pdf2word-portfolio](https://github.com/Moaiz-khan/pdf2word-portfolio) was created, its public visibility verified, and source pushed to `main` after owner-approved workflow authorization.
- [CI run 50610997432](https://github.com/Moaiz-khan/pdf2word-portfolio/actions/runs/50610997432) passed against commit `ba0aec6c7470a8652e40f25b730d9aeb281f2081` on Linux/Python 3.12.
- All 16 tests passed with Tesseract installed. The scanned-document test requires editable OCR text when Tesseract is available, so successful OCR recognition was verified remotely.
- Docker built successfully, started as its configured unprivileged user, and passed `/healthz` plus real PDF upload, DOCX download and editable-text verification with Linux worker resource limits enabled.
- Docker/usable Linux runtime is unavailable locally; the above container checks were performed in GitHub Actions rather than claimed as local checks.

## Browser-only GitHub Pages version

- The owner's screenshot confirmed PythonAnywhere's monthly renewal requirement; it does not meet the requested long-lived setup without renewal. GitHub Pages is now the primary path and is enabled with GitHub Actions publishing and HTTPS.
- Built a self-contained 62.8 MiB static artifact using Pyodide 0.28.3, browser-compatible PyMuPDF, the original analyzer/extractor/DOCX writer and local Tesseract.js OCR. Original desktop/server functionality remains available.
- Isolated headless Chrome tests against the local static artifact passed: editable DOCX text, ruled table, image, batch ZIP, English OCR, malformed/encrypted/page-limit rejection, file-size rejection, cancellation and mobile layout.
- The tests observed only same-origin GETs (or local data/blob URLs), with no document uploads or third-party requests and no page JavaScript errors.
- [GitHub Pages build, browser tests and deployment](https://github.com/Moaiz-khan/pdf2word-portfolio/actions/runs/50613897409) succeeded on 2026-12-20 against application commit `ed8de57`. The parallel [native regression/container workflow](https://github.com/Moaiz-khan/pdf2word-portfolio/actions/runs/50613897425) also passed.
- Verified live URL: [https://moaiz-khan.github.io/pdf2word-portfolio/](https://moaiz-khan.github.io/pdf2word-portfolio/), with HTTPS enforced.
- Repeated the full browser integration suite against that public URL: editable DOCX text, table, image, batch ZIP, English OCR, malformed/encrypted/page-limit rejection, file-size limit, cancellation and mobile layout all passed.
- Public test observed 116 requests, all same-origin GETs or local data/blob resources, with zero page JavaScript errors. No PDF/document contents were uploaded. Local test screenshots and machine-readable results are in the ignored `.local/pages-live-verification/` directory.
- Final tracked-source scan found no matching private keys or API-token patterns. Git contains no `.local` artifacts, PDF/DOCX/ZIP documents, .env files or private keys.

## Convert-button startup investigation

- A follow-up user report described selecting a file and tapping Convert with no apparent result. A fresh live Chrome test still produced a DOCX with verified editable text, table and image; the exact user's browser/file failure has not been identified.
- Reproduced a real silent failure by making the browser expose `Worker` but throw a `SecurityError` during construction. The previous code disabled the controls before establishing an error handler, left the status at "file(s) selected", and raised an uncaught exception.
- The fix catches worker creation failures, restores the controls, and shows an actionable error. Loading and conversion now change the button label, show an indeterminate progress bar, and report engine preparation stages. Controls explicitly show an initialization message before JavaScript is ready.
- OCR code loads only when needed, avoiding an unnecessary startup dependency for digital PDFs. Versioned script URLs avoid stale frontend cache mismatches.
- The download action is now labeled "Download Word document (.docx)" and the completion status explicitly directs the user to click it. Regression cases simulate blocked workers and stalled runtime loading in addition to the conversion suite.

## Optional server hosts

- Render requested card verification for the owner's account and is unsuitable under the no-card requirement. PythonAnywhere was configured as an alternative but requires monthly extension on the free plan, so it is no longer the primary path.
- A WSGI entry point and explicit worker-interpreter configuration have been added for embedded Python hosting. Actual PythonAnywhere deployment, dependency installation and OCR availability remain unverified.
- A Render service has not yet been created or verified.
- The optional server host URLs were not verified; the browser-only GitHub Pages site above is the completed public deployment.

The owner approved public source under `Moaiz-khan`, signed in using GitHub CLI, approved workflow authorization, and requested long-lived free hosting such as GitHub Pages. Never substitute a planned hostname for a verified live URL.
