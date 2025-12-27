import re
from collections import defaultdict
from typing import Dict, List, Set, Tuple

from .indicators import INDICATORS


def build_keyword_map() -> Dict[str, Set[str]]:
    return {ind["id"]: set(ind["keywords"]) for ind in INDICATORS}


def select_candidate_pages(pages: List[Dict[str, str]], indicator_id: str, max_pages: int = 12) -> List[Dict[str, str]]:
    """
    Simple keyword-based candidate selector: counts keyword hits per page.
    Returns top-N pages with non-zero hits.
    """
    keywords = build_keyword_map().get(indicator_id, set())
    scores: List[Tuple[int, int]] = []  # (page_idx, score)
    pattern = re.compile("|".join(re.escape(k) for k in keywords), re.IGNORECASE) if keywords else None
    for idx, page in enumerate(pages):
        text = page["text"]
        score = len(pattern.findall(text)) if pattern else 0
        if score > 0:
            scores.append((idx, score))
    scores.sort(key=lambda x: x[1], reverse=True)
    selected = [pages[i] for i, _ in scores[:max_pages]]
    return selected











