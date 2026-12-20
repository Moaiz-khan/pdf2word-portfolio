class PDFAnalyzer:
    def __init__(self, doc):
        self.doc = doc

    def analyze_page(self, page):
        """
        Determines if a page is text-based ('digital'), image-based ('scanned'), or 'mixed'.
        Simple heuristic: check ratio of text area to image area.
        """
        text = page.get_text("text").strip()

        # If there's a reasonable amount of text, it's digital or mixed.
        # But if there's very little text, it might be scanned.
        if len(text) > 50:
            return 'digital'

        images = page.get_images(full=True)
        if images and len(text) <= 50:
            return 'scanned'

        return 'digital'  # Default to digital to try extraction
