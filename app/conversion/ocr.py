import pytesseract
from PIL import Image
import io
import os
import shutil

class OCREngine:
    def __init__(self):
        command = os.environ.get("TESSERACT_CMD") or shutil.which("tesseract")
        if not command and os.name == "nt":
            for root in (os.environ.get("ProgramFiles", "C:/Program Files"),
                         os.environ.get("LOCALAPPDATA", "")):
                candidate = os.path.join(root, "Tesseract-OCR", "tesseract.exe")
                if os.path.isfile(candidate):
                    command = candidate
                    break
        if command:
            pytesseract.pytesseract.tesseract_cmd = command
        self.is_available = True
        try:
            # Just test if tesseract is installed
            pytesseract.get_tesseract_version()
        except Exception:
            self.is_available = False

    def process_page(self, page):
        if not self.is_available:
            return None

        try:
            pix = page.get_pixmap(dpi=300)
            with Image.open(io.BytesIO(pix.tobytes("png"))) as img:
                text = pytesseract.image_to_string(img, timeout=20)
            return text.strip() if text.strip() else None
        except Exception as e:
            print(f"OCR failed: {e}")
            return None
