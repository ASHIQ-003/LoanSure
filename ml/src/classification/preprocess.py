"""Text cleaning and specification-preserving normalization for purchase descriptions."""

import re
import unicodedata
from typing import Optional

UNIT_PATTERNS = [
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:kgs?|kilograms?)\b", re.I), r"\1 kg"),
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:gms?|grams?)\b", re.I), r"\1 g"),
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:ltrs?|litres?|liters?|l)\b", re.I), r"\1 l"),
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:ml|milliliters?)\b", re.I), r"\1 ml"),
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:watts?|w)\b", re.I), r"\1w"),
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:pcs|pieces?)\b", re.I), r"\1 pcs"),
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:mtrs?|meters?|m)\b", re.I), r"\1 m"),
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:mm)\b", re.I), r"\1mm"),
]


def normalize_description(text: Optional[str]) -> str:
    """
    Clean and normalize purchase description while preserving numbers, units, and product specs.
    Example: 'Industrial sewing machine, heavy duty, 550W' -> 'industrial sewing machine heavy duty 550w'
    """
    if not text:
        return ""
    s = unicodedata.normalize("NFKC", str(text))
    s = s.lower().strip()
    # Replace punctuation separators with spaces, preserving alphanumeric, '.', '/', '-'
    s = re.sub(r"[,;:()\[\]{}|\"'!?*]+", " ", s)
    for pat, repl in UNIT_PATTERNS:
        s = pat.sub(repl, s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def is_valid_description(text: Optional[str], min_len: int = 2) -> bool:
    n = normalize_description(text)
    if len(n) < min_len:
        return False
    # Reject pure punctuation or pure digits
    if not re.search(r"[a-z]", n):
        return False
    return True
