"""Canonical OCR token schema and coordinate normalizer for LoanTrack Phase 3."""

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Sequence


@dataclass
class OCRToken:
    token_id: str
    page_number: int
    text: str
    confidence: float
    x_min: float
    y_min: float
    x_max: float
    y_max: float
    reading_order: int
    norm_x_min: float = 0.0
    norm_y_min: float = 0.0
    norm_x_max: float = 0.0
    norm_y_max: float = 0.0

    @property
    def width(self) -> float:
        return max(0.0, self.x_max - self.x_min)

    @property
    def height(self) -> float:
        return max(0.0, self.y_max - self.y_min)

    @property
    def x_center(self) -> float:
        return (self.x_min + self.x_max) / 2.0

    @property
    def y_center(self) -> float:
        return (self.y_min + self.y_max) / 2.0

    @property
    def bbox(self) -> List[float]:
        return [round(self.x_min, 2), round(self.y_min, 2), round(self.x_max, 2), round(self.y_max, 2)]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PageOCRResult:
    page_number: int
    width: int
    height: int
    tokens: List[OCRToken] = field(default_factory=list)
    raw_ocr: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "page_number": self.page_number,
            "width": self.width,
            "height": self.height,
            "tokens": [t.to_dict() for t in self.tokens],
            "raw_ocr": self.raw_ocr,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PageOCRResult":
        tokens = [OCRToken(**t) for t in data.get("tokens", [])]
        return cls(
            page_number=data["page_number"],
            width=data["width"],
            height=data["height"],
            tokens=tokens,
            raw_ocr=data.get("raw_ocr"),
        )


def polygon_to_bbox(poly: Sequence[Sequence[float]]) -> List[float]:
    xs = [float(pt[0]) for pt in poly]
    ys = [float(pt[1]) for pt in poly]
    return [min(xs), min(ys), max(xs), max(ys)]


def normalize_paddle_page(
    rec_texts: Sequence[str],
    rec_scores: Sequence[float],
    rec_polys: Sequence[Any],
    page_number: int,
    page_width: int,
    page_height: int,
    preserve_raw: bool = True,
) -> PageOCRResult:
    """Convert raw PaddleOCR outputs into sorted, normalized OCRToken objects."""
    raw_items = []
    w = max(1, int(page_width))
    h = max(1, int(page_height))

    for idx, text in enumerate(rec_texts):
        txt = str(text).strip()
        if not txt:
            continue
        conf = float(rec_scores[idx]) if idx < len(rec_scores) else 0.0
        poly = rec_polys[idx] if idx < len(rec_polys) else [[0, 0], [0, 0], [0, 0], [0, 0]]
        if hasattr(poly, "tolist"):
            poly = poly.tolist()
        if len(poly) == 4 and isinstance(poly[0], (int, float)):
            x_min, y_min, x_max, y_max = [float(v) for v in poly]
        else:
            x_min, y_min, x_max, y_max = polygon_to_bbox(poly)
        raw_items.append((txt, conf, x_min, y_min, x_max, y_max))

    # Reading order: group into approximate horizontal bands by y_center, then sort left-to-right
    heights = [max(1.0, it[5] - it[3]) for it in raw_items]
    med_h = sorted(heights)[len(heights) // 2] if heights else 12.0
    band_tol = max(4.0, med_h * 0.5)
    raw_items.sort(key=lambda it: (round(((it[3] + it[5]) / 2.0) / band_tol), it[2]))

    tokens: List[OCRToken] = []
    for order, (txt, conf, x_min, y_min, x_max, y_max) in enumerate(raw_items):
        tokens.append(
            OCRToken(
                token_id=f"p{page_number}_t{order:04d}",
                page_number=page_number,
                text=txt,
                confidence=round(conf, 4),
                x_min=round(x_min, 2),
                y_min=round(y_min, 2),
                x_max=round(x_max, 2),
                y_max=round(y_max, 2),
                reading_order=order,
                norm_x_min=round(x_min / w, 5),
                norm_y_min=round(y_min / h, 5),
                norm_x_max=round(x_max / w, 5),
                norm_y_max=round(y_max / h, 5),
            )
        )

    raw_payload = None
    if preserve_raw:
        raw_payload = {
            "rec_texts": [str(t) for t in rec_texts],
            "rec_scores": [float(s) for s in rec_scores],
        }

    return PageOCRResult(
        page_number=page_number,
        width=w,
        height=h,
        tokens=tokens,
        raw_ocr=raw_payload,
    )
