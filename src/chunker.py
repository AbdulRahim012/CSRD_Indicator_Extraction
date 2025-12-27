"""
On-demand page extraction for indicator-by-indicator processing.
Extracts only the pages needed for the current indicator.
"""
import gc
import time
from pathlib import Path
from typing import List, Dict, Any, Set
import fitz  # PyMuPDF


def table_to_markdown(table: List[List[str]]) -> str:
    """Convert a table to markdown format."""
    if not table or not table[0]:
        return ""
    
    def clean_cell(cell):
        if cell is None:
            return ""
        return str(cell).replace("\n", " ").strip()
    
    rows = [[clean_cell(c) for c in row] for row in table]
    
    if all(all(c == "" for c in row) for row in rows):
        return ""
    
    lines = []
    header = rows[0]
    lines.append("| " + " | ".join(header) + " |")
    lines.append("| " + " | ".join(["---"] * len(header)) + " |")
    
    for row in rows[1:]:
        while len(row) < len(header):
            row.append("")
        lines.append("| " + " | ".join(row[:len(header)]) + " |")
    
    return "\n".join(lines)


def find_pages_for_indicator(pdf_path: Path, keywords: List[str], max_pages: int = 10) -> List[int]:
    """
    Quick scan to find pages containing indicator-specific keywords.
    Returns list of page numbers (1-indexed).
    """
    matching_pages = set()
    keywords_lower = [kw.lower() for kw in keywords]
    
    print(f"      Scanning for pages with keywords: {', '.join(keywords[:3])}...")
    
    with fitz.open(pdf_path) as doc:
        n_pages = len(doc)
        
        # Quick scan in batches
        for i in range(0, n_pages, 20):  # Process 20 pages at a time
            batch_end = min(i + 20, n_pages)
            
            for page_idx in range(i, batch_end):
                try:
                    page = doc[page_idx]
                    text = page.get_text("text").lower()
                    
                    # Check if any keyword appears
                    for keyword in keywords_lower:
                        if keyword in text:
                            matching_pages.add(page_idx + 1)  # 1-indexed
                            # Include adjacent pages for context
                            if page_idx > 0:
                                matching_pages.add(page_idx)
                            if page_idx < n_pages - 1:
                                matching_pages.add(page_idx + 2)
                            break
                except:
                    pass
            
            # Cleanup every batch
            if (i + 20) % 200 == 0:
                gc.collect()
                time.sleep(0.05)
    
    # Sort and limit
    sorted_pages = sorted(matching_pages)
    
    if len(sorted_pages) > max_pages:
        # Prioritize pages with more keywords
        page_scores = {}
        with fitz.open(pdf_path) as doc:
            for page_num in sorted_pages:
                try:
                    text = doc[page_num - 1].get_text("text").lower()
                    score = sum(1 for kw in keywords_lower if kw in text)
                    page_scores[page_num] = score
                except:
                    page_scores[page_num] = 0
        
        sorted_pages = sorted(page_scores.keys(), key=lambda p: page_scores[p], reverse=True)[:max_pages]
    
    print(f"      Found {len(sorted_pages)} candidate pages: {sorted_pages[:5]}{'...' if len(sorted_pages) > 5 else ''}")
    return sorted_pages


def extract_pages_on_demand(pdf_path: Path, page_numbers: List[int]) -> List[Dict[str, Any]]:
    """
    Extract specific pages on-demand with full table extraction.
    Only processes the requested pages.
    """
    chunks = []
    
    # Phase 1: Extract text from requested pages
    print(f"      Extracting text from {len(page_numbers)} pages...")
    
    with fitz.open(pdf_path) as doc:
        for page_num in page_numbers:
            try:
                page = doc[page_num - 1]  # 0-indexed
                text = page.get_text("text")
                
                chunks.append({
                    "page": page_num,
                    "text": text,
                    "tables_md": "",
                    "combined": text,
                })
            except:
                chunks.append({
                    "page": page_num,
                    "text": "",
                    "tables_md": "",
                    "combined": "",
                })
    
    gc.collect()
    time.sleep(0.2)
    
    # Phase 2: Extract tables with pdfplumber (only for these pages)
    print(f"      Extracting tables from {len(page_numbers)} pages...")
    
    try:
        import pdfplumber
        
        with pdfplumber.open(pdf_path) as pdf:
            for i, chunk in enumerate(chunks):
                page_num = chunk["page"]
                page_idx = page_num - 1  # 0-indexed
                
                try:
                    page = pdf.pages[page_idx]
                    
                    # Try with explicit table settings
                    table_settings = {
                        "vertical_strategy": "lines",
                        "horizontal_strategy": "lines",
                        "intersection_tolerance": 5,
                    }
                    tables = page.extract_tables(table_settings)
                    
                    # Fallback to text strategy
                    if not tables:
                        table_settings_text = {
                            "vertical_strategy": "text",
                            "horizontal_strategy": "text",
                        }
                        tables = page.extract_tables(table_settings_text)
                    
                    if tables:
                        tables_md_parts = []
                        for table in tables:
                            md = table_to_markdown(table)
                            if md:
                                tables_md_parts.append(md)
                        
                        if tables_md_parts:
                            tables_md = "\n\n".join(tables_md_parts)
                            chunk["tables_md"] = tables_md
                            chunk["combined"] = chunk["text"] + "\n\n### TABLES ###\n\n" + tables_md
                except Exception as e:
                    pass  # Continue on error
                
                # Cleanup after each page
                if (i + 1) % 3 == 0:  # Every 3 pages
                    gc.collect()
                    time.sleep(0.2)
        
        gc.collect()
        
    except Exception as e:
        print(f"      Warning: Table extraction error: {e}")
    
    return chunks


def extract_chunks(pdf_path: Path) -> List[Dict[str, Any]]:
    """
    For indicator-by-indicator processing, this is a placeholder.
    Actual extraction happens in extract_pages_on_demand().
    """
    # This function is kept for compatibility but won't be used
    # in indicator-by-indicator mode
    return []


def find_pages_with_keywords(chunks: List[Dict], keywords: List[str]) -> List[int]:
    """Find pages containing specific keywords."""
    matching_pages = []
    keywords_lower = [kw.lower() for kw in keywords]
    
    for chunk in chunks:
        text_lower = chunk["combined"].lower()
        if any(kw in text_lower for kw in keywords_lower):
            matching_pages.append(chunk["page"])
    
    return matching_pages
