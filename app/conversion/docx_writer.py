from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
import io

class DocxWriter:
    def __init__(self, output_path):
        self.output_path = output_path
        self.doc = Document()
        sections = self.doc.sections
        for section in sections:
            section.top_margin = Pt(18)
            section.bottom_margin = Pt(18)
            section.left_margin = Pt(18)
            section.right_margin = Pt(18)

    def add_page(self, width, height):
        if len(self.doc.sections) > 0:
            section = self.doc.sections[-1]
            section.page_width = Pt(width)
            section.page_height = Pt(height)

    def add_page_break(self):
        self.doc.add_page_break()

    def create_paragraph(self, alignment=None):
        p = self.doc.add_paragraph()

        # Remove Word's default huge paragraph spacing
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE

        if alignment == 'center':
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif alignment == 'right':
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        elif alignment == 'justify':
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        return p

    def add_span(self, p, text, font_name=None, font_size=None, color=None, is_bold=False, is_italic=False):
        run = p.add_run(text)
        if font_name:
            run.font.name = font_name
        if font_size:
            run.font.size = Pt(font_size)
        if color:
            try:
                r = (color >> 16) & 255
                g = (color >> 8) & 255
                b = color & 255
                run.font.color.rgb = RGBColor(r, g, b)
            except:
                pass

        run.bold = is_bold
        run.italic = is_italic
        return run

    def add_paragraph(self, text, font_name=None, font_size=None, color=None, is_bold=False, is_italic=False, alignment=None):
        p = self.create_paragraph(alignment)
        self.add_span(p, text, font_name, font_size, color, is_bold, is_italic)
        return p

    def add_image(self, image_bytes, width=None):
        try:
            image_stream = io.BytesIO(image_bytes)
            if width:
                self.doc.add_picture(image_stream, width=Pt(width))
            else:
                self.doc.add_picture(image_stream)
        except Exception as e:
            print(f"Failed to add image: {e}")

    def add_page_image(self, page):
        try:
            pix = page.get_pixmap(dpi=150)
            img_bytes = pix.tobytes("png")
            self.add_image(img_bytes, width=page.rect.width)
        except Exception as e:
            print(f"Failed to add page image: {e}")

    def add_ocr_text(self, ocr_text):
        self.doc.add_paragraph(ocr_text)

    def add_table(self, table_data):
        if not table_data or not table_data[0]:
            return

        rows = len(table_data)
        cols = len(table_data[0])

        table = self.doc.add_table(rows=rows, cols=cols)
        table.style = 'Table Grid'
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        for i, row in enumerate(table_data):
            for j, cell_text in enumerate(row):
                if cell_text:
                    table.cell(i, j).text = str(cell_text).replace('\n', ' ').strip()

    def save(self):
        self.doc.save(self.output_path)
