# Deployment runbook

**Current hosting path:** use [GitHub Pages with local browser conversion](GITHUB_PAGES.md). It needs no card, paid backend or monthly renewal button. The Render instructions below are retained for the optional Python server; Render requested a card for this account.

The owner must approve public source before publication. A private GitHub repository can also power a public application through Render's GitHub integration.

For this deployment, the owner approved public source and it has been pushed to [Moaiz-khan/pdf2word-portfolio](https://github.com/Moaiz-khan/pdf2word-portfolio). `origin` already points there. Do not create another repository or add a second `origin`. The GitHub CLI is available locally at `.local/tools/gh/bin/gh.exe`, authenticated with the owner-approved `workflow` scope required by the CI configuration. The owner already has a Render account; continue at the Render section below.

## GitHub

1. Sign in at [GitHub](https://github.com/login). Complete authentication there; never paste passwords, tokens or recovery codes into chat.
2. Open [Create repository](https://github.com/new).
3. Name it `pdf2word-portfolio`. Use description: `PDF to Word converter with web and desktop interfaces, OCR, and safe batch processing`.
4. Choose **Private** unless you explicitly approve public source. Leave automatic README, .gitignore and license creation unchecked.
5. Create the repository and copy its HTTPS URL.
6. In PowerShell, replace `YOUR_USERNAME` below with the actual repository owner:

```powershell
Set-Location 'E:\PROJECTS\PDF TO WORD PROJECT'
git remote add origin https://github.com/YOUR_USERNAME/pdf2word-portfolio.git
git push -u origin main
```

Git Credential Manager is configured locally. Follow its browser sign-in prompt during push. If `origin` already exists, inspect it with `git remote -v`, then use `git remote set-url origin ...` if necessary.

If a commit still needs an author identity, use your display name and GitHub no-reply email from **Settings → Emails**. Configure only this repository:

```powershell
git config user.name 'YOUR_DISPLAY_NAME'
git config user.email 'YOUR_GITHUB_NOREPLY_EMAIL'
git commit -m 'Prepare PDF2Word web app for free hosting'
git push -u origin main
```

Review `git diff --cached --stat` before committing. Virtual environments, caches, .env files, local documents, private-key extensions and `.local/` are excluded. The existing `test_simple (1).docx` is intentionally excluded.

## Render: zero-cost deployment

1. Sign in at [Render](https://dashboard.render.com). If creating an account, personally review and accept its terms.
2. Choose **New → Web Service** and select the GitHub repository.
3. If connecting GitHub, review and authorize the integration yourself. Limit repository access to `pdf2word-portfolio` when available.
4. Set name to `pdf2word-portfolio` or an available variant, branch to `main`, and runtime/language to **Docker**.
5. Use Dockerfile path `./Dockerfile`. Leave root directory blank. Docker supplies build/start commands.
6. Select **Free** and confirm the recurring price is **$0**. Do not enter payment details or choose upgrades. If card verification is required, stop and report it.
7. Under **Advanced**, set health check path `/healthz`; add `PORT=8000` and `OMP_THREAD_LIMIT=1`. No secrets are required.
8. Click **Deploy Web Service**. Wait for the build and **Live** status.
9. Copy the actual HTTPS `onrender.com` URL from the dashboard; the hostname is assigned by Render.

Alternatively use **New → Blueprint** and connect the repository. Review `render.yaml`: it must create only one Free web service, with no database, disk or paid resource.

## Verify production

Replace the URL below with the one Render actually assigns:

```powershell
.\venv\Scripts\python.exe scripts/smoke_test.py https://YOUR-ACTUAL-SERVICE.onrender.com
```

Expected: healthy status and `PASS: generated PDF uploaded, DOCX downloaded, editable text verified.` The Docker service should report `ocr: true`. The first request can take about a minute to wake the Free instance.

Open the same URL in your browser, upload `.local/portfolio-sample.pdf` if available, click **Convert to Word**, and inspect the downloaded DOCX. Also check a two-file batch and non-PDF rejection. Confirm GitHub **Actions** passes the Linux/container checks.

Add actual URLs to the README only after verifying them. No public URL has been verified yet.

## Operations

- Keep the service on Free without payment details or paid resources.
- Do not add keep-alive traffic to evade the idle policy.
- Monitor monthly runtime, bandwidth and build allowances.
- Future commits on the linked branch trigger deployments; inspect Render and GitHub Actions separately.
- Use desktop mode for confidential or large documents.
- Review dependency updates and rerun tests. Rebuilding Docker receives OS package updates.
- Roll back by redeploying a previous successful commit in Render. Temporary documents are not recoverable from the application.
