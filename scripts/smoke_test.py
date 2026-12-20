"""Exercise a running local or deployed app with a generated, nonprivate PDF."""
import io
import json
import sys
import urllib.request
import uuid

import pymupdf
from docx import Document

def main():
    base = sys.argv[1].rstrip("/")
    with urllib.request.urlopen(base + "/healthz", timeout=120) as response:
        health = json.load(response)
        assert health["status"] == "ok"
        print("Health:", health)
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 72), "PDF2Word live verification: editable portfolio sample.")
        pdf = doc.tobytes()
    boundary = "pdf2word-" + uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"portfolio-sample.pdf\"\r\n"
            "Content-Type: application/pdf\r\n\r\n").encode() + pdf + f"\r\n--{boundary}--\r\n".encode()
    request = urllib.request.Request(base + "/convert", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "X-PDF2Word-Upload": "1"})
    with urllib.request.urlopen(request, timeout=180) as response:
        document = Document(io.BytesIO(response.read()))
        text = "\n".join(p.text for p in document.paragraphs)
        assert "PDF2Word live verification" in text, text
        print("PASS: generated PDF uploaded, DOCX downloaded, editable text verified.")


if __name__ == "__main__":
    main()
