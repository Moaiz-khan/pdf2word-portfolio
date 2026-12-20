import os
import pymupdf as fitz  # PyMuPDF
from app.conversion.analyzer import PDFAnalyzer
from app.conversion.docx_writer import DocxWriter
from app.conversion.text_extractor import TextExtractor
from app.conversion.ocr import OCREngine

class ConversionManager:
    def __init__(self, pdf_path, output_folder=None):
        self.pdf_path = pdf_path
        self.output_folder = output_folder
        self.doc = None
        self.docx_writer = None

    def get_output_path(self):
        base_name = os.path.splitext(os.path.basename(self.pdf_path))[0]

        if self.output_folder:
            out_dir = self.output_folder
        else:
            out_dir = os.path.dirname(self.pdf_path)

        out_path = os.path.join(out_dir, f"{base_name}.docx")

        # Handle duplicate files
        counter = 1
        while os.path.exists(out_path):
            out_path = os.path.join(out_dir, f"{base_name} ({counter}).docx")
            counter += 1

        return out_path

    def convert(self, is_cancelled_callback=None):
        try:
            return self._convert(is_cancelled_callback)
        finally:
            if self.doc is not None and not self.doc.is_closed:
                self.doc.close()

    def _convert(self, is_cancelled_callback=None):
        try:
            self.doc = fitz.open(self.pdf_path)
        except Exception as e:
            print(f"Failed to open PDF: {e}")
            return False

        if self.doc.is_encrypted:
            print("PDF is encrypted/password protected.")
            self.doc.close()
            return False

        out_path = self.get_output_path()
        self.docx_writer = DocxWriter(out_path)

        analyzer = PDFAnalyzer(self.doc)
        ocr_engine = OCREngine()
        text_extractor = TextExtractor(self.docx_writer)

        for page_num in range(len(self.doc)):
            if is_cancelled_callback and is_cancelled_callback():
                self.doc.close()
                return False

            page = self.doc.load_page(page_num)
            page_type = analyzer.analyze_page(page)

            # Setup page size
            rect = page.rect
            self.docx_writer.add_page(rect.width, rect.height)

            if page_type == 'scanned':
                # Use OCR
                ocr_data = ocr_engine.process_page(page)
                if ocr_data:
                    self.docx_writer.add_ocr_text(ocr_data)
                else:
                    # fallback to image
                    self.docx_writer.add_page_image(page)
            else:
                # Extract text, images and tables sequentially
                text_extractor.process_page(page)

            if page_num < len(self.doc) - 1:
                self.docx_writer.add_page_break()

        self.docx_writer.save()
        self.doc.close()
        return True
