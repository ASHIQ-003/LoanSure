"""Evaluation metrics and deterministic field extraction for LoanTrack OCR benchmark."""

import re
from typing import Dict, Optional, Tuple


def _levenshtein(seq1, seq2) -> int:
    if len(seq1) < len(seq2):
        return _levenshtein(seq2, seq1)
    if len(seq2) == 0:
        return len(seq1)
    prev = list(range(len(seq2) + 1))
    for i, c1 in enumerate(seq1):
        curr = [i + 1]
        for j, c2 in enumerate(seq2):
            insertions = prev[j + 1] + 1
            deletions = curr[j] + 1
            substitutions = prev[j] + (c1 != c2)
            curr.append(min(insertions, deletions, substitutions))
        prev = curr
    return prev[-1]


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def compute_cer(pred: str, gt: str) -> float:
    gt_n = normalize_whitespace(gt)
    pred_n = normalize_whitespace(pred)
    if not gt_n:
        return 0.0 if not pred_n else 1.0
    return _levenshtein(pred_n, gt_n) / len(gt_n)


def compute_wer(pred: str, gt: str) -> float:
    gt_w = normalize_whitespace(gt).split()
    pred_w = normalize_whitespace(pred).split()
    if not gt_w:
        return 0.0 if not pred_w else 1.0
    return _levenshtein(pred_w, gt_w) / len(gt_w)


def normalize_amount_str(val: Optional[str]) -> Optional[float]:
    if val is None:
        return None
    s = str(val).replace(",", "").replace("₹", "").replace("Rs.", "").replace("Rs", "").strip()
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    if not m:
        return None
    try:
        return round(float(m.group(0)), 2)
    except ValueError:
        return None


def normalize_date_str(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    s = re.sub(r"\s+", " ", str(val).strip())
    # Try common numeric formats DD/MM/YYYY, DD-MM-YYYY, YYYY-MM-DD
    m = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", s)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.search(r"(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})", s)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    return s.lower()


def extract_invoice_fields_deterministic(text: str) -> Dict[str, Optional[str]]:
    """Lightweight deterministic field extractor for OCR benchmark comparison."""
    t = text or ""
    lines = [ln.strip() for ln in t.splitlines() if ln.strip()]

    # GSTIN (15-char Indian GSTIN pattern)
    gstin = None
    m_gst = re.search(r"\b\d{2}[A-Z]{5}\d{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}\b", t.upper())
    if m_gst:
        gstin = m_gst.group(0)

    # Invoice number
    inv_no = None
    m_inv = re.search(
        r"(?:invoice\s*(?:no|number|#)|inv\s*(?:no|#)|bill\s*(?:no|#)|receipt\s*(?:no|#))\s*[:.\-]?\s*([A-Z0-9\-/]{3,24})",
        t,
        re.IGNORECASE,
    )
    if m_inv:
        inv_no = m_inv.group(1).strip()

    # Date
    inv_date = None
    m_date = re.search(
        r"\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{4}[-/]\d{1,2}[-/]\d{1,2})\b",
        t,
    )
    if m_date:
        inv_date = normalize_date_str(m_date.group(1))

    # Grand total (prefer lines mentioning total/amount due/grand total, including next line if label-only)
    total = None
    total_candidates = []
    num_pat = r"(?:₹|rs\.?|rm|idr|\$|£|€|eur)?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)"
    for idx, ln in enumerate(lines):
        if re.search(r"(?:grand\s*total|total\s*amount|net\s*amount|amount\s*payable|total)\b", ln, re.IGNORECASE):
            if not re.search(r"sub\s*total|subtotal|item\s*count|total\s*qty", ln, re.IGNORECASE):
                nums = re.findall(num_pat, ln, re.IGNORECASE)
                if not nums and idx + 1 < len(lines):
                    nums = re.findall(num_pat, lines[idx + 1], re.IGNORECASE)
                for n in nums:
                    amt = normalize_amount_str(n)
                    if amt is not None and amt > 0:
                        total_candidates.append(amt)
    if total_candidates:
        total = str(total_candidates[-1])

    # Supplier name (first non-generic header line)
    vendor = None
    for ln in lines[:6]:
        if len(ln) >= 3 and not re.search(r"^(tax\s*invoice|invoice|receipt|gstin|date|bill|cash\s*memo)\b", ln, re.IGNORECASE):
            vendor = ln[:80]
            break

    return {
        "supplier_name": vendor,
        "supplier_gstin": gstin,
        "invoice_number": inv_no,
        "invoice_date": inv_date,
        "invoice_total": total,
    }
