"""Bounded process for handling untrusted PDF data; no shell or network calls."""
import json
import sys
from pathlib import Path


def resource_limits():
    if sys.platform == "linux":
        import resource
        # Leave room for the web server on a small free container.
        resource.setrlimit(resource.RLIMIT_AS, (384 * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_FSIZE, (25 * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_CPU, (75, 80))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def convert_batch(folder):
    import pymupdf
    from app.conversion.manager import ConversionManager

    inputs = sorted(folder.glob("*.pdf"))
    pages = 0
    for source in inputs:
        try:
            with pymupdf.open(source) as document:
                if not document.is_pdf:
                    return "Only valid PDF documents are supported."
                # Reject protected PDFs; never attempt password recovery.
                if document.is_encrypted:
                    return "Password-protected PDFs are not supported."
                if not 1 <= len(document) <= 20:
                    return "Each PDF must contain between 1 and 20 pages."
                pages += len(document)
                if pages > 40:
                    return "A batch may contain at most 40 pages in total."
                for page in document:
                    rect = page.rect
                    if (rect.width <= 0 or rect.height <= 0 or
                            rect.width > 2000 or rect.height > 2000 or
                            rect.width * rect.height * (300 / 72) ** 2 > 20_000_000):
                        return "A page is too large to render safely. Use standard paper sizes."
        except Exception:
            return "A PDF is damaged or could not be read."
    for source in inputs:
        if not ConversionManager(str(source), str(folder)).convert():
            return "A document could not be converted."
    return None


if __name__ == "__main__":
    job = Path(sys.argv[1])
    resource_limits()
    try:
        error = convert_batch(job)
        result = {"error": error} if error else {"ok": True}
    except Exception:
        result = {"error": "Conversion failed. Try a simpler PDF or a smaller batch."}
    (job / "result.json").write_text(json.dumps(result), encoding="utf-8")
    sys.exit(1 if "error" in result else 0)
