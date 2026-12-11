"""Experiment C: OCR text normalization and similarity for near-duplicate detection."""

import re
from typing import Dict, Set

from rapidfuzz import fuzz


def normalize_ocr_text(text: str) -> str:
    s = (text or "").lower().strip()
    # Normalize Indian currency symbols & punctuation while preserving alphanumeric identifiers
    s = re.sub(r"[₹$,;:()\[\]{}|\"'!?*]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def token_jaccard(t1: str, t2: str) -> float:
    s1: Set[str] = set(t1.split())
    s2: Set[str] = set(t2.split())
    if not s1 or not s2:
        return 0.0
    return len(s1 & s2) / len(s1 | s2)


def compute_ocr_similarity(text1: str, text2: str) -> Dict[str, float]:
    n1 = normalize_ocr_text(text1)
    n2 = normalize_ocr_text(text2)
    if not n1 or not n2:
        return {"jaccard": 0.0, "rapidfuzz_ratio": 0.0, "token_set": 0.0, "ocr_text_similarity": 0.0}

    jac = token_jaccard(n1, n2)
    rf_ratio = fuzz.ratio(n1, n2) / 100.0
    rf_tset = fuzz.token_set_ratio(n1, n2) / 100.0
    combined = 0.4 * rf_ratio + 0.3 * rf_tset + 0.3 * jac
    return {
        "jaccard": round(jac, 4),
        "rapidfuzz_ratio": round(rf_ratio, 4),
        "token_set": round(rf_tset, 4),
        "ocr_text_similarity": round(combined, 4),
    }
