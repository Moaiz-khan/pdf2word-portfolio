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

## Still requires public deployment verification

- Render requested card verification for the owner's account and is therefore unsuitable under the no-card requirement. PythonAnywhere Beginner is the new deployment candidate; its free signup and Flask/WSGI documentation have been checked.
- A WSGI entry point and explicit worker-interpreter configuration have been added for embedded Python hosting. Actual PythonAnywhere deployment, dependency installation and OCR availability remain unverified.
- A Render service has not yet been created or verified.
- No public application URL has yet been tested with a real PDF.

The owner approved public source under `Moaiz-khan`, signed in using GitHub CLI, and approved workflow authorization. Render setup and live verification remain required. Never substitute a planned hostname for a verified live URL.
