# PythonAnywhere: deployment without a payment card

**Optional server configuration:** the primary portfolio deployment now uses [GitHub Pages](GITHUB_PAGES.md), avoiding PythonAnywhere's monthly free-app extension requirement. These instructions remain available for the Python backend.

Render requested card verification for the owner's account, so it cannot satisfy this deployment's no-card requirement. Do not enter billing details there. PythonAnywhere offers a free Beginner account and Flask WSGI hosting; its public Beginner registration form does not ask for payment details.

This path preserves the conversion engine and desktop app. It does not run Docker or Waitress: PythonAnywhere serves `web.app` through WSGI. Compatibility on the owner's actual host still needs verification, especially the PyMuPDF wheel, conversion subprocess limits and installed OCR.

## 1. Create a free account

1. Open [Beginner signup](https://www.pythonanywhere.com/registration/register/beginner/).
2. Choose a username, enter your email and password, and personally review the terms.
3. Complete registration and email verification. Choose the free Beginner plan; do not upgrade or provide payment details.
4. Save the username. It determines the default `USERNAME.pythonanywhere.com` hostname. Only an actual deployed URL should be described as live.

## 2. Install in a Bash console

Open **Consoles → Bash**, then run:

```bash
git clone https://github.com/Moaiz-khan/pdf2word-portfolio.git
cd ~/pdf2word-portfolio
mkvirtualenv --python=/usr/bin/python3.12 pdf2word
python -m pip install --no-cache-dir --only-binary=:all: -r requirements-web.txt
python -m pip check
python -c "import pymupdf, flask, docx; print('Conversion imports OK')"
command -v tesseract
tesseract --list-langs
```

Use Python 3.12 if offered by your account. Otherwise choose a supported Python version 3.12 or newer consistently in both virtualenv creation and the Web tab. If a binary wheel is unavailable or the host's Linux system is too old, stop and share the error rather than starting a large native build or changing package versions blindly.

Install only `requirements-web.txt`: the desktop requirements include Qt, which is unnecessary and can exceed the free account's disk quota. `--no-cache-dir` avoids retaining downloaded wheels. If Tesseract is absent or English data is unavailable, digital PDF conversion still works and scanned pages fall back to images; successful OCR must be separately verified before claiming it.

## 3. Configure the web app

1. Open **Web → Add a new web app**.
2. Accept your free `USERNAME.pythonanywhere.com` domain.
3. Choose **Manual configuration**, then **Python 3.12** (matching the virtualenv).
4. Set **Source code** and **Working directory** to `/home/USERNAME/pdf2word-portfolio`.
5. Set **Virtualenv** to `/home/USERNAME/.virtualenvs/pdf2word`.
6. Open the **WSGI configuration file** link. Replace its default contents with the following, substituting your actual account username:

```python
import sys

project = "/home/USERNAME/pdf2word-portfolio"
if project not in sys.path:
    sys.path.insert(0, project)

from deploy.pythonanywhere_wsgi import application
```

7. Save and return to the Web tab. Enable **Force HTTPS** if that option is available, then click **Reload**.
8. Open the exact HTTPS domain shown on the Web tab.

Do not run `server.py` or `app.run()` in a console to publish the application. The WSGI entry point imports the app and explicitly selects the virtualenv's Python for conversion workers. This avoids accidentally launching the embedded WSGI executable as a Python interpreter.

## 4. Verify

Open `https://USERNAME.pythonanywhere.com/healthz`: expect `status: ok`; `ocr` reflects whether Tesseract is on PATH. Then share the actual public application URL so it can be tested with a synthetic PDF and the downloaded DOCX inspected for editable text.

From the local Windows workspace, verification is:

```powershell
.\venv\Scripts\python.exe scripts/smoke_test.py https://USERNAME.pythonanywhere.com
```

Also test scanned PDF OCR if available, a two-file batch, invalid uploads and temporary cleanup. If you see a server error, open **Web → Log files → Error log** and provide the relevant error after checking it contains no credentials.

## Free-plan limits

The current [free account documentation](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) lists one web app with one worker, 512 MiB of disk, two consoles and a one-month web-app expiry. The [pricing page](https://www.pythonanywhere.com/pricing/) also lists restricted outbound Internet access and 100 CPU seconds per day for consoles/tasks; that console allowance is not the web-app CPU allowance. Log in and extend the app before its displayed expiry date. This is a small public demo without an uptime guarantee.

Host request/resource limits can be lower than the application's own limits. Keep portfolio sample PDFs small and avoid uploading confidential documents. Free accounts cannot install OS packages with sudo; do not assume Docker, a custom domain, or arbitrary Tesseract language packs are available.

## Updates

In a Bash console:

```bash
workon pdf2word
cd ~/pdf2word-portfolio
git pull --ff-only
python -m pip install --no-cache-dir --only-binary=:all: -r requirements-web.txt
```

Then click **Web → Reload** and repeat the HTTP smoke test.
