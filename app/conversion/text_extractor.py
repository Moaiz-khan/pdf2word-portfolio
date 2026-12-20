import pymupdf as fitz

class TextExtractor:
    def __init__(self, docx_writer):
        self.writer = docx_writer

    def process_page(self, page):
        # 1. Find tables using lines strategy to avoid false positives on normal paragraphs
        tables = page.find_tables(strategy="lines")
        table_items = []
        table_rects = []

        if tables:
            for table in tables:
                table_rects.append(table.bbox)
                table_items.append({
                    'type': 'table',
                    'bbox': table.bbox,
                    'data': table.extract()
                })

        # 2. Get text/image blocks
        blocks = page.get_text("dict")["blocks"]

        # Filter out text blocks that are inside tables
        filtered_blocks = []
        for block in blocks:
            bbox = block['bbox']
            block_rect = fitz.Rect(bbox)

            # Check intersection with tables
            is_in_table = False
            for t_rect in table_rects:
                t_fitz_rect = fitz.Rect(t_rect)
                # If block is mostly inside the table, skip it
                intersect = block_rect & t_fitz_rect
                if intersect.get_area() > 0.5 * block_rect.get_area():
                    is_in_table = True
                    break

            if not is_in_table:
                filtered_blocks.append({
                    'type': 'text' if block['type'] == 0 else 'image',
                    'bbox': bbox,
                    'data': block
                })

        text_blocks = [b for b in filtered_blocks if b['type'] == 'text']
        img_blocks = [b for b in filtered_blocks if b['type'] == 'image']

        # 1. Initialize regions with image blocks and vector drawings
        regions = []
        for img in img_blocks:
            img_rect = fitz.Rect(img['bbox'])
            if img_rect.get_area() > 0.8 * page.rect.get_area():
                continue # Skip full page backgrounds
            regions.append(img_rect)

        for path in page.get_drawings():
            path_rect = path['rect']
            # Skip full page backgrounds and extremely tiny dots
            if path_rect.get_area() > 0.8 * page.rect.get_area() or path_rect.get_area() < 10:
                continue
            regions.append(path_rect)

        # Consolidate overlapping regions
        def consolidate(region_list):
            stable = False
            while not stable:
                stable = True
                for i in range(len(region_list)):
                    for j in range(i + 1, len(region_list)):
                        inf_i = region_list[i] + (-20, -20, 20, 20)
                        inf_j = region_list[j] + (-20, -20, 20, 20)
                        if inf_i.intersects(inf_j):
                            region_list[i].include_rect(region_list[j])
                            region_list.pop(j)
                            stable = False
                            break
                    if not stable:
                        break
            return region_list

        regions = consolidate(regions)

        # 2. Assign text blocks to regions or keep standalone
        standalone_text = []
        for txt in text_blocks:
            txt_rect = fitz.Rect(txt['bbox'])
            inf_txt = txt_rect + (-20, -20, 20, 20)

            touched = []
            for r in regions:
                inf_r = r + (-20, -20, 20, 20)
                if inf_r.intersects(inf_txt):
                    touched.append(r)

            if not touched:
                standalone_text.append(txt)
            else:
                base_r = touched[0]
                base_r.include_rect(txt_rect)
                for other_r in touched[1:]:
                    base_r.include_rect(other_r)
                    regions.remove(other_r)

        # 3. Create final elements list
        final_elements = []
        for txt in standalone_text:
            final_elements.append(txt)

        for r in regions:
            final_elements.append({
                'type': 'image',
                'bbox': (r.x0, r.y0, r.x1, r.y1),
                'data': {'bbox': (r.x0, r.y0, r.x1, r.y1)}
            })

        filtered_blocks = final_elements

        # 3. Combine and sort vertically
        all_elements = table_items + filtered_blocks
        all_elements.sort(key=lambda e: (e['bbox'][1], e['bbox'][0]))

        # 4. Write to docx
        page_rect = page.rect

        for el in all_elements:
            if el['type'] == 'table':
                self.writer.add_table(el['data'])
            elif el['type'] == 'text':
                self._process_text_block(el['data'], page_rect)
            elif el['type'] == 'image':
                self._process_image_block(el['data'], page)

    def _process_text_block(self, block, page_rect):
        for line in block.get("lines", []):
            bbox = line['bbox']
            center_x = (bbox[0] + bbox[2]) / 2
            page_center = page_rect.width / 2

            align = 'left'
            if abs(center_x - page_center) < 20:
                align = 'center'
            elif bbox[2] > page_rect.width - 50 and bbox[0] > page_center:
                align = 'right'

            p = self.writer.create_paragraph(alignment=align)

            for span in line.get("spans", []):
                text = span.get("text", "")
                if not text:
                    continue

                font_name = span.get("font", "Arial")
                is_bold = "bold" in font_name.lower() or "black" in font_name.lower()
                is_italic = "italic" in font_name.lower() or "oblique" in font_name.lower()

                if "-" in font_name:
                    font_name = font_name.split("-")[0]
                elif "," in font_name:
                    font_name = font_name.split(",")[0]

                font_size = span.get("size", 11)
                color = span.get("color", 0)

                # Check if color is white or very light (R>200, G>200, B>200)
                try:
                    r = (color >> 16) & 255
                    g = (color >> 8) & 255
                    b = color & 255
                    if r > 200 and g > 200 and b > 200:
                        color = 0  # Force to black
                except:
                    pass

                self.writer.add_span(
                    p,
                    text,
                    font_name=font_name,
                    font_size=font_size,
                    color=color,
                    is_bold=is_bold,
                    is_italic=is_italic
                )

    def _process_image_block(self, block, page):
        if "bbox" in block:
            try:
                rect = fitz.Rect(block['bbox'])
                pix = page.get_pixmap(clip=rect, dpi=150)
                img_bytes = pix.tobytes("png")
                width = block['bbox'][2] - block['bbox'][0]
                self.writer.add_image(img_bytes, width=width)
            except Exception as e:
                print(f"Failed to process image block: {e}")
