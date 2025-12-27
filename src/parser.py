from pathlib import Path
from typing import List, Dict, Any

import fitz  # PyMuPDF
import pdfplumber


def extract_pages(path: Path) -> List[Dict[str, Any]]:
    """
    Parse PDF to page-level text using PyMuPDF, with pdfplumber fallback for empty pages.
    Returns list of dicts: {"page": int, "text": str}
    """
    pages: List[Dict[str, Any]] = []
    with fitz.open(path) as doc:
        for i, page in enumerate(doc, start=1):
            text = page.get_text("text", flags=fitz.TEXT_PRESERVE_LIGATURES | fitz.TEXT_INHIBIT_SPACES)
            pages.append({"page": i, "text": text})

    # Fallback for blank pages
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            if not pages[i - 1]["text"].strip():
                pages[i - 1]["text"] = page.extract_text() or ""
    return pages











