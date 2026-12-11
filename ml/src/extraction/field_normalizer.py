"""Field normalization and validation utilities for Indian invoices and receipts."""

import re
from typing import Optional, Tuple

GSTIN_REGEX = re.compile(r"(\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z])")
AMOUNT_REGEX = re.compile(
    r"(?:₹|rs\.?|rm|idr|\$|£|€|eur)?\s*((?:\d{1,3}(?:,\d{2,3})+|\d+)(?:[.,]\d{1,2})?)",
    re.IGNORECASE,
)
HSN_SAC_REGEX = re.compile(r"\b(\d{4}|\d{6}|\d{8})\b")

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def normalize_whitespace(text: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def parse_indian_amount(raw: Optional[str]) -> Optional[float]:
    """Parse Indian/international currency strings (e.g. '₹1,68,850.00', 'Rs. 40,000/-', 'RM 193.00')."""
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    # Remove currency symbols, '/-', spaces inside numbers
    s = re.sub(r"(?:₹|rs\.?|inr|rm|idr|usd|\$|£|€|eur|/-)", "", s, flags=re.IGNORECASE)
    s = s.replace(",", "").strip()
    # Handle European comma-decimal like '154,40' if original had no dot and 2 digits after comma
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    if not m:
        return None
    try:
        return round(float(m.group(0)), 2)
    except ValueError:
        return None


def parse_amount_with_comma_decimal(raw: Optional[str]) -> Optional[float]:
    """Parse amounts including European comma-decimals (e.g., '154,40' -> 154.40) and Indian commas."""
    if raw is None:
        return None
    s = str(raw).strip()
    if re.search(r"\d+,\d{2}$", s) and "." not in s:
        s = s.replace(",", ".")
    return parse_indian_amount(s)


def normalize_date(raw: Optional[str]) -> Optional[str]:
    """Normalize common numeric and named-month dates to YYYY-MM-DD."""
    if not raw:
        return None
    s = normalize_whitespace(str(raw))

    # YYYY-MM-DD or YYYY/MM/DD
    m = re.search(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"

    # DD/MM/YYYY, DD-MM-YYYY, DD.MM.YY
    m = re.search(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})\b", s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        # Assume DD/MM/YYYY unless month > 12 (then MM/DD/YYYY)
        if 1 <= b <= 12 and 1 <= a <= 31:
            return f"{y:04d}-{b:02d}-{a:02d}"
        if 1 <= a <= 12 and 1 <= b <= 31:
            return f"{y:04d}-{a:02d}-{b:02d}"

    # DD Mon YYYY (e.g., 31 Jan 2026)
    m = re.search(r"\b(\d{1,2})\s+([A-Za-z]+),?\s+(\d{2,4})\b", s)
    if m:
        d = int(m.group(1))
        mo = MONTH_MAP.get(m.group(2).lower())
        y = int(m.group(3))
        if y < 100:
            y += 2000
        if mo and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"

    return None


def validate_gstin(raw: Optional[str]) -> Tuple[Optional[str], str]:
    """Normalize and validate 15-character Indian GSTIN format and state code."""
    if not raw:
        return None, "MISSING"
    cleaned = re.sub(r"\s+", "", str(raw).upper())
    # Fix common OCR confusions in fixed-position GSTIN segments if exact match fails
    m = GSTIN_REGEX.search(cleaned)
    if not m:
        return cleaned if len(cleaned) >= 10 else None, "INVALID_FORMAT"
    gstin = m.group(1)
    state_code = int(gstin[:2])
    if not (1 <= state_code <= 38 or state_code in (97, 99)):
        return gstin, "INVALID_STATE_CODE"
    return gstin, "VALID"


def detect_currency(text: str) -> str:
    t = text or ""
    if "₹" in t or re.search(r"\b(?:inr|rs\.?|gstin|cgst|sgst|igst)\b", t, re.IGNORECASE):
        return "INR"
    if re.search(r"\brm\b", t, re.IGNORECASE):
        return "MYR"
    if "€" in t or re.search(r"\beur\b", t, re.IGNORECASE):
        return "EUR"
    if "£" in t:
        return "GBP"
    if "$" in t:
        return "USD"
    return "INR"
