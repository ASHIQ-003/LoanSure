"""Document-type routing for preprocessing and table reconstruction."""

from typing import Any, Dict, List, Optional

from ml.src.ocr.token_schema import OCRToken


def classify_document_type(
    quality_info: Dict[str, Any],
    tokens: Optional[List[OCRToken]] = None,
    width: int = 0,
    height: int = 0,
) -> Dict[str, Any]:
    """Classify document into a processing route using quality & layout signals (never GT)."""
    metrics = quality_info.get("metrics", {})
    w = width or int(metrics.get("width", 0) or 0)
    h = height or int(metrics.get("height", 0) or 0)
    aspect = (h / max(1, w)) if w > 0 else 1.0

    skew = abs(float(metrics.get("skew_deg", 0.0) or 0.0))
    lap_var = float(metrics.get("laplacian_var", 100.0) or 100.0)
    contrast = float(metrics.get("contrast_std", 50.0) or 50.0)
    issues = set(quality_info.get("issues", []))

    # Narrow tall aspect ratio often indicates thermal/folded receipts
    is_tall_receipt = aspect >= 1.85

    if tokens:
        full_text = " ".join(t.text.lower() for t in tokens)
        has_gst_header = any(k in full_text for k in ("tax invoice", "gstin", "hsn", "cgst", "sgst"))
    else:
        has_gst_header = False

    if is_tall_receipt and not has_gst_header:
        doc_type = "folded_mobile_receipt" if (skew >= 1.5 or "LOW_CONTRAST" in issues or lap_var < 120.0) else "thermal_receipt"
        reason = f"Tall receipt aspect={aspect:.2f}, skew={skew:.2f}deg, gst_header={has_gst_header}"
    elif is_tall_receipt and has_gst_header:
        doc_type = "thermal_receipt"
        reason = f"Tall thermal GST receipt aspect={aspect:.2f}"
    elif skew < 0.6 and lap_var >= 150.0 and contrast >= 40.0 and "LOW_BRIGHTNESS" not in issues:
        doc_type = "clean_digital"
        reason = f"High sharpness ({lap_var:.1f}), minimal skew ({skew:.2f}deg)"
    elif skew < 1.0 and contrast >= 35.0:
        doc_type = "flat_scan"
        reason = f"Low skew ({skew:.2f}deg) with scan-like contrast ({contrast:.1f})"
    else:
        doc_type = "structured_photo"
        reason = f"Camera/skew signals detected (skew={skew:.2f}deg, lap={lap_var:.1f}, contrast={contrast:.1f})"

    return {
        "document_type": doc_type,
        "reason": reason,
        "aspect_ratio": round(aspect, 3),
        "skew_deg": round(skew, 2),
    }
