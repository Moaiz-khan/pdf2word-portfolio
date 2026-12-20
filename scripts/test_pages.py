"""Headless browser integration checks against a built local or public Pages site."""
import argparse
import io
import json
import tempfile
import zipfile
from pathlib import Path

import pymupdf
from docx import Document
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright


def make_pdf(path, text="PDF2Word portfolio browser sample: editable text, kept on your device.", pages=1,
             encrypted=False, table=False, scanned=False):
    with pymupdf.open() as doc:
        for number in range(pages):
            page = doc.new_page()
            if scanned:
                image = Image.new("RGB", (1600, 600), "white")
                font_path = "C:/Windows/Fonts/arial.ttf" if __import__('sys').platform == 'win32' else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
                ImageDraw.Draw(image).text((60, 100), "Portfolio OCR sample document", font=ImageFont.truetype(font_path, 52), fill="black")
                data = io.BytesIO()
                image.save(data, format="PNG")
                page.insert_image(pymupdf.Rect(40, 80, 555, 300), stream=data.getvalue())
            else:
                page.insert_text((72, 50), text)
            if table:
                for x in (72, 220, 368):
                    page.draw_line((x, 100), (x, 180))
                for y in (100, 140, 180):
                    page.draw_line((72, y), (368, y))
                for position, value in [((80, 125), "Feature"), ((230, 125), "Status"),
                                         ((80, 165), "Conversion"), ((230, 165), "Working")]:
                    page.insert_text(position, value)
                picture = io.BytesIO()
                Image.new("RGB", (100, 60), "blue").save(picture, format="PNG")
                page.insert_image(pymupdf.Rect(72, 250, 172, 310), stream=picture.getvalue())
        kwargs = dict(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="sample", owner_pw="owner") if encrypted else {}
        doc.save(path, **kwargs)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--browser", help="Optional local Chromium/Chrome executable")
    parser.add_argument("--output", default=".local/pages-test-results")
    parser.add_argument("--quick", action="store_true", help="Verify one real conversion only")
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pages-samples-", dir=output) as temporary, sync_playwright() as runner:
        folder = Path(temporary)
        sample = folder / "sample.pdf"
        make_pdf(sample, table=True)
        options = {"headless": True}
        if args.browser:
            options["executable_path"] = args.browser
        browser = runner.chromium.launch(**options)
        page = browser.new_page(accept_downloads=True)
        errors, requests = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: requests.append((request.method, request.url)))
        page.on("console", lambda message: print("BROWSER", message.type, message.text) if message.type == "error" else None)
        page.goto(args.url, wait_until="networkidle")

        def convert(paths):
            page.locator("#files").set_input_files([str(p.resolve()) for p in paths])
            page.locator("#convert").click()
            try:
                page.locator("#convert:not([disabled])").wait_for(state="visible", timeout=190000)
            except Exception:
                print("STATUS AT TIMEOUT:", page.locator("#status").inner_text())
                raise
            status = page.locator("#status").inner_text()
            print("CONVERSION:", status)
            if page.locator("#download").is_hidden():
                raise AssertionError(status)
            with page.expect_download() as pending:
                page.locator("#download").click()
            data = Path(pending.value.path()).read_bytes()
            assert page.locator("#convert").is_enabled()
            return data

        result = Document(io.BytesIO(convert([sample])))
        assert "PDF2Word portfolio browser sample" in "\n".join(p.text for p in result.paragraphs)
        assert result.tables[0].cell(1, 0).text == "Conversion"
        assert len(result.inline_shapes) >= 1
        checks = ["editable text", "table", "image", "DOCX download"]
        if not args.quick:
            # A browser can expose Worker but block construction. That must not
            # leave the Convert button disabled with no visible error.
            blocked = browser.new_page()
            blocked_errors = []
            blocked.on('pageerror', lambda error: blocked_errors.append(str(error)))
            blocked.add_init_script("window.Worker = class { constructor() { throw new DOMException('Blocked for regression test', 'SecurityError'); } };")
            blocked.goto(args.url, wait_until='networkidle')
            blocked.locator('#files').set_input_files(str(sample.resolve()))
            blocked.locator('#convert').click()
            assert blocked.locator('#convert').is_enabled(), 'Worker startup failure left the button disabled'
            assert 'could not start' in blocked.locator('#status').inner_text()
            assert not blocked_errors, blocked_errors
            blocked.close()
            checks.append('blocked worker startup recovery')

            # The loading state must be visible even when runtime downloads stall.
            stalled = browser.new_page()
            held = []
            stalled.route('**/runtime/pyodide.js', lambda route: held.append(route))
            stalled.goto(args.url, wait_until='networkidle')
            stalled.locator('#files').set_input_files(str(sample.resolve()))
            stalled.locator('#convert').click()
            assert stalled.locator('#convert').inner_text() == 'Loading engine…'
            assert stalled.locator('#progress').is_visible()
            stalled.locator('#cancel').click()
            assert stalled.locator('#convert').is_enabled()
            assert stalled.locator('#progress').is_hidden()
            stalled.close()
            checks.append('visible slow-start feedback and cancellation')

            with zipfile.ZipFile(io.BytesIO(convert([sample, sample]))) as archive:
                assert archive.namelist() == ["document-1.docx", "document-2.docx"]
            checks.append("batch ZIP")
            scanned = folder / "scanned.pdf"
            make_pdf(scanned, scanned=True)
            result = Document(io.BytesIO(convert([scanned])))
            assert "Portfolio" in " ".join(p.text for p in result.paragraphs), "OCR must return editable text"
            checks.append("English OCR")
            for name, contents, kwargs in [("fake.pdf", b"not a PDF", {}), ("locked.pdf", None, {"encrypted": True}),
                                             ("long.pdf", None, {"pages": 21})]:
                path = folder / name
                if contents:
                    path.write_bytes(contents)
                else:
                    make_pdf(path, **kwargs)
                page.locator("#files").set_input_files(str(path.resolve()))
                page.locator("#convert").click()
                page.locator("#convert:not([disabled])").wait_for(state="visible", timeout=190000)
                assert page.locator("#download").is_hidden()
                print("REJECTED:", page.locator("#status").inner_text())
            checks.append("invalid, encrypted and oversized page-count rejection")
            oversized = folder / "oversized.pdf"
            oversized.write_bytes(b"%PDF-" + b"0" * (10 * 1024**2))
            page.locator("#files").set_input_files(str(oversized.resolve()))
            page.locator("#convert").click()
            assert "10 MiB" in page.locator("#status").inner_text()
            page.locator("#files").set_input_files(str(sample.resolve()))
            page.locator("#convert").click()
            page.locator("#cancel").click()
            assert "Cancelled" in page.locator("#status").inner_text()
            assert page.locator("#convert").is_enabled()
            checks += ["file-size limit", "cancellation"]
        # All assets are same-origin GETs; documents never leave the browser.
        assert all(method == "GET" for method, url in requests), requests
        origin = args.url.split("/", 3)[:3]
        origin = "/".join(origin) + "/"
        assert all(url.startswith(origin) or url.startswith(("blob:", "data:")) for method, url in requests), requests
        assert not errors, errors
        checks.append("no uploads or third-party requests")
        page.locator("#clear").click()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Mobile overflow"
        page.screenshot(path=str(output / "mobile.png"), full_page=True)
        page.set_viewport_size({"width": 1280, "height": 900})
        page.screenshot(path=str(output / "desktop.png"), full_page=True)
        report = {"url": args.url, "checks": checks, "network_requests": len(requests), "page_errors": errors}
        (output / "results.json").write_text(json.dumps(report, indent=2))
        print("PASS:", json.dumps(report))
        browser.close()


if __name__ == "__main__":
    main()
