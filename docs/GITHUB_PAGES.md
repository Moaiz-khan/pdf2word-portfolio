# GitHub Pages: free static deployment

This is the primary hosting path. It requires no card or bank account, runs no server-side Python, and has no monthly renewal button. It remains subject to GitHub's free-service policies and usage limits; no provider guarantees free hosting forever.

## Architecture

1. GitHub Actions builds a static artifact from the allowlisted `pages/` interface and selected original conversion modules.
2. Pyodide 0.28.3 supplies CPython 3.13, PyMuPDF 1.26.3, Pillow 11.3.0, lxml 6.0.0 and typing-extensions 4.14.1 as WebAssembly-compatible packages. python-docx 1.2.0 is a pure Python wheel.
3. The original `PDFAnalyzer`, `TextExtractor` and `DocxWriter` run inside a disposable browser worker. Native `ConversionManager` and desktop behavior remain available separately.
4. Tesseract.js 6.0.1, Tesseract.js-core 6.0.0 and the pinned English language package perform OCR in a separate local worker. Failure falls back to page images, as in the original app.
5. Downloads are DOCX or ZIP blobs. Input documents are never transmitted. The runtime's virtual job directory is deleted, and workers are terminated when finished, cancelled or timed out.

The site contains about 63 MiB of runtime artifacts, but browsers only fetch selected components. Python packages are checked against manifest/PyPI SHA-256 hashes at build time. JavaScript/OCR package URLs pin exact published versions. All visitor dependencies are hosted on the same origin as the app, avoiding external CDN/API requests. Build artifacts contain no virtual environment, credentials, existing user documents or `.local` files outside the generated static directory.

## Deployment

The repository owner has already approved public source and deployment. GitHub Pages must be enabled with **Source: GitHub Actions** under repository **Settings → Pages**. The included `.github/workflows/pages.yml` builds, tests and deploys after relevant pushes to `main`, or when manually triggered from Actions.

The workflow uses only GitHub-hosted Actions and Pages for a public repository. Do not add a billing method or paid hosting. Its deploy job has `pages: write` and `id-token: write` solely to publish the verified static artifact through GitHub's Pages deployment action.

The verified live site is [https://moaiz-khan.github.io/pdf2word-portfolio/](https://moaiz-khan.github.io/pdf2word-portfolio/). [Build, browser tests and Pages deployment](https://github.com/Moaiz-khan/pdf2word-portfolio/actions/runs/50613897409) succeeded on 2026-12-20, followed by the full integration suite against the actual public URL.

## Verification

The workflow tests the local built artifact before publishing. It generates synthetic PDFs, verifies editable text, tables, images, OCR and batch ZIP downloads, checks malformed/password-protected/page/file-limit cases, and tests cancellation and responsive layout. It also checks that there are no POSTs or third-party network requests.

After deployment, run:

```powershell
.\venv\Scripts\python.exe scripts/test_pages.py https://moaiz-khan.github.io/pdf2word-portfolio/
```

`--browser` can point to an existing local Chrome executable. Otherwise install the test browser with `python -m playwright install chromium`. These are isolated headless test sessions using synthetic samples, not the user's everyday browser profile.

Static hosting has no `/healthz` or `/convert` Python API. Use the browser integration script rather than the server-only HTTP smoke test.

## Limits

- Application: 5 files, 10 MiB each, 20 MiB combined; 20 pages per file, 40 combined; 25 MiB output.
- Up to 180 seconds engine startup, 90 seconds conversion, 30 seconds per OCR request; cancellation terminates workers.
- Browser resource availability varies. Heavy PDFs can exhaust a small device's memory even with limits. Modern desktop browsers are recommended.
- PyMuPDF's browser build is experimental and uses a different version from native Python. The tests cover the preserved core features rather than promising perfect layout fidelity.
- First use downloads a large engine; subsequent requests can use HTTP cache.
- GitHub Pages currently has a 1 GiB published-site limit and soft 100 GiB/month bandwidth allowance. See [official limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits).
- A public educational portfolio demo is the intended use, without commercial transactions or a paid SaaS business.

## Optional Hugging Face static deployment

The same generated artifact can be hosted as a [Static HTML Space](https://huggingface.co/docs/hub/main/spaces-sdks-static), which is free without a compute subscription. Use `sdk: static` and `app_file: index.html`, and upload the generated site contents, including runtime/vendor directories. Docker/Gradio compute Spaces have different subscription requirements. No Hugging Face account or duplicate deployment is needed for the GitHub Pages site.
