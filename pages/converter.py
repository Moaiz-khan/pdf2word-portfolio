"""Browser adapter reusing the original analyzer, extractor and DOCX writer."""
import base64
import io
import shutil
import zipfile
from pathlib import Path

import pymupdf
from app.conversion.analyzer import PDFAnalyzer
from app.conversion.docx_writer import DocxWriter
from app.conversion.text_extractor import TextExtractor
from js import browser_ocr, browser_progress


async def convert_browser_batch():
    folder = Path("/job")
    inputs = sorted(folder.glob("*.pdf"))
    outputs = []
    warnings = 0
    try:
        if not 1 <= len(inputs) <= 5:
            raise ValueError("Choose between 1 and 5 PDF files.")
        if sum(p.stat().st_size for p in inputs) > 20 * 1024**2:
            raise ValueError("The batch exceeds 20 MiB.")
        total_pages = 0
        for source in inputs:
            if source.stat().st_size > 10 * 1024**2:
                raise ValueError("Each PDF must be at most 10 MiB.")
            if not source.read_bytes()[:1024].lstrip().startswith(b"%PDF-"):
                raise ValueError("A selected file is not a valid PDF.")
            try:
                with pymupdf.open(source) as document:
                    if not document.is_pdf:
                        raise ValueError("Only PDF documents are supported.")
                    if document.is_encrypted:
                        raise ValueError("Password-protected PDFs are not supported.")
                    if not 1 <= len(document) <= 20:
                        raise ValueError("Each PDF must contain between 1 and 20 pages.")
                    total_pages += len(document)
                    if total_pages > 40:
                        raise ValueError("Use at most 40 pages per batch.")
                    for page in document:
                        rect = page.rect
                        if (rect.width <= 0 or rect.height <= 0 or rect.width > 2000 or rect.height > 2000
                                or rect.width * rect.height * (300 / 72)**2 > 20_000_000):
                            raise ValueError("A page is too large to render safely.")
            except pymupdf.FileDataError:
                raise ValueError("A PDF is damaged or could not be read.") from None
        completed = 0
        for index, source in enumerate(inputs, 1):
            output = folder / f"document-{index}.docx"
            writer = DocxWriter(str(output))
            extractor = TextExtractor(writer)
            with pymupdf.open(source) as document:
                analyzer = PDFAnalyzer(document)
                for number, page in enumerate(document):
                    browser_progress(f"Document {index} of {len(inputs)} · page {number + 1} of {len(document)}")
                    writer.add_page(page.rect.width, page.rect.height)
                    if analyzer.analyze_page(page) == "scanned":
                        pix = page.get_pixmap(dpi=200)
                        encoded = base64.b64encode(pix.tobytes("png")).decode("ascii")
                        text = await browser_ocr("data:image/png;base64," + encoded)
                        if text and text.strip():
                            writer.add_ocr_text(text.strip())
                        else:
                            writer.add_page_image(page)
                            warnings += 1
                    else:
                        extractor.process_page(page)
                    completed += 1
                    if number < len(document) - 1:
                        writer.add_page_break()
            writer.save()
            outputs.append(output)
            if sum(p.stat().st_size for p in outputs) > 25 * 1024**2:
                raise ValueError("Output exceeds 25 MiB. Try a smaller batch.")
        if len(outputs) == 1:
            result = Path("/document-1.docx")
            shutil.copyfile(outputs[0], result)
        else:
            result = Path("/pdf2word-documents.zip")
            with zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED) as archive:
                for output in outputs:
                    archive.write(output, arcname=output.name)
        return str(result), warnings
    finally:
        shutil.rmtree(folder, ignore_errors=True)
