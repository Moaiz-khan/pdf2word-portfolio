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

## Still requires remote verification

- Tesseract is absent locally: scan testing exercised image fallback, not successful OCR recognition.
- Docker/usable Linux runtime is unavailable locally: Linux memory limits, Docker image and installed OCR must pass the included CI/container checks after pushing.
- The public GitHub repository [Moaiz-khan/pdf2word-portfolio](https://github.com/Moaiz-khan/pdf2word-portfolio) was created and its visibility verified. The first push requires an additional GitHub workflow authorization; publication and CI results are pending.
- A Render service has not yet been created or verified.
- No public application URL has yet been tested with a real PDF.

The owner approved public source under `Moaiz-khan` and signed in using GitHub CLI. Workflow authorization and Render setup remain required. Never substitute a planned hostname for a verified live URL.
