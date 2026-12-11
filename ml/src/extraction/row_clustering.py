"""Spatial row clustering for OCR tokens across varying invoice layouts."""

from dataclasses import dataclass, field
from typing import List

from ml.src.ocr.token_schema import OCRToken


@dataclass
class TokenRow:
    row_index: int
    page_number: int
    y_min: float
    y_max: float
    y_center: float
    tokens: List[OCRToken] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(t.text for t in self.tokens)

    @property
    def avg_confidence(self) -> float:
        if not self.tokens:
            return 0.0
        return round(sum(t.confidence for t in self.tokens) / len(self.tokens), 4)

    @property
    def bbox(self) -> List[float]:
        if not self.tokens:
            return [0.0, 0.0, 0.0, 0.0]
        return [
            round(min(t.x_min for t in self.tokens), 2),
            round(min(t.y_min for t in self.tokens), 2),
            round(max(t.x_max for t in self.tokens), 2),
            round(max(t.y_max for t in self.tokens), 2),
        ]


def cluster_tokens_into_rows(tokens: List[OCRToken], y_tolerance_ratio: float = 0.55) -> List[TokenRow]:
    """Group OCR tokens on a single page into horizontal rows sorted top-to-bottom, left-to-right."""
    if not tokens:
        return []

    heights = sorted(max(4.0, t.height) for t in tokens)
    median_h = heights[len(heights) // 2]
    tol = max(5.0, median_h * y_tolerance_ratio)

    sorted_tokens = sorted(tokens, key=lambda t: (t.y_center, t.x_min))
    rows: List[TokenRow] = []

    for tok in sorted_tokens:
        placed = False
        # Check the last few rows for vertical alignment (guard against tall multi-line boxes)
        for row in reversed(rows[-5:]):
            if abs(tok.y_center - row.y_center) <= tol:
                row.tokens.append(tok)
                row.y_min = min(row.y_min, tok.y_min)
                row.y_max = max(row.y_max, tok.y_max)
                row.y_center = sum(t.y_center for t in row.tokens) / len(row.tokens)
                placed = True
                break
        if not placed:
            rows.append(
                TokenRow(
                    row_index=len(rows),
                    page_number=tok.page_number,
                    y_min=tok.y_min,
                    y_max=tok.y_max,
                    y_center=tok.y_center,
                    tokens=[tok],
                )
            )

    rows.sort(key=lambda r: r.y_center)
    for idx, row in enumerate(rows):
        row.row_index = idx
        row.tokens.sort(key=lambda t: t.x_min)
    return rows
