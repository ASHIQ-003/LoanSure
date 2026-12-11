"""Column boundary detection and interval-based token assignment."""

import re
from typing import Dict, List, Tuple

from ml.src.extraction.row_clustering import TokenRow
from ml.src.ocr.token_schema import OCRToken

_NUM_PAT = re.compile(r"^-?[\d,]+(?:\.\d+)?$")


def _is_numeric_token(txt: str) -> bool:
    s = txt.strip().replace("₹", "").replace("Rs.", "").replace("Rs", "").replace("%", "").strip()
    return bool(_NUM_PAT.match(s))


def compute_column_intervals(
    header_cols: Dict[str, float],
    body_rows: List[TokenRow],
    page_width: float = 2000.0,
) -> List[Tuple[str, float, float, float]]:
    """Build sorted [(col_name, x_left, x_center, x_right)] intervals refined by body tokens."""
    if not header_cols:
        return []

    # Sort columns left-to-right
    sorted_cols = sorted(header_cols.items(), key=lambda kv: kv[1])

    # Refine centers of numeric columns using body tokens within ±65px of header x_center
    refined: List[Tuple[str, float]] = []
    for name, hx in sorted_cols:
        if name == "description":
            refined.append((name, hx))
            continue
        xs: List[float] = []
        for row in body_rows[:12]:
            for tok in row.tokens:
                if abs(tok.x_center - hx) <= 65.0 and (_is_numeric_token(tok.text) or name in ("hsn_sac", "unit")):
                    xs.append(tok.x_center)
        if xs:
            xs.sort()
            refined.append((name, xs[len(xs) // 2]))
        else:
            refined.append((name, hx))

    refined.sort(key=lambda kv: kv[1])

    intervals: List[Tuple[str, float, float, float]] = []
    for i, (name, cx) in enumerate(refined):
        x_left = 0.0 if i == 0 else (refined[i - 1][1] + cx) / 2.0
        x_right = page_width if i == len(refined) - 1 else (cx + refined[i + 1][1]) / 2.0
        intervals.append((name, x_left, cx, x_right))
    return intervals


def assign_tokens_to_columns(
    tokens: List[OCRToken],
    intervals: List[Tuple[str, float, float, float]],
) -> Dict[str, List[OCRToken]]:
    """Assign each token to its column interval (handling wide left-aligned descriptions cleanly)."""
    buckets: Dict[str, List[OCRToken]] = {name: [] for name, _, _, _ in intervals}
    if not intervals:
        return buckets

    for tok in tokens:
        assigned = None
        # For description column, check if token starts inside description interval (left-aligned text)
        for name, xl, cx, xr in intervals:
            if xl <= tok.x_center < xr:
                assigned = name
                break
        if assigned is None:
            assigned = min(intervals, key=lambda it: abs(tok.x_center - it[2]))[0]
        buckets[assigned].append(tok)

    return buckets
