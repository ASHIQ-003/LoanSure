"""Explainable rule-based document router (Phase 13)."""

from typing import Any, Dict

DOCUMENT_TYPES = [
    "STRUCTURED_INVOICE",
    "FLAT_SCAN",
    "MOBILE_INVOICE_PHOTO",
    "THERMAL_RECEIPT",
    "FOLDED_RECEIPT",
    "HANDWRITTEN_DOCUMENT",
    "UNKNOWN_DOCUMENT",
]


def classify_document_rule_based(features: Dict[str, Any]) -> Dict[str, Any]:
    """Classify document type using image geometry, margin clutter, and OCR structure signals."""
    if not features.get("readable", False):
        return {"document_type": "UNKNOWN_DOCUMENT", "confidence": 1.0, "reason": "Image unreadable"}

    w = features.get("width", 0)
    h = features.get("height", 0)
    if min(w, h) < 120:
        return {"document_type": "UNKNOWN_DOCUMENT", "confidence": 0.9, "reason": f"Too low resolution ({w}x{h})"}

    bg_std = float(features.get("background_std", 0.0))
    border_edge = float(features.get("border_edge_density", 0.0))
    skew = float(features.get("skew_deg", 0.0))
    aspect = float(features.get("aspect_ratio", 1.0))
    lap = float(features.get("laplacian_var", 100.0))
    has_gst = int(features.get("has_gst_keywords", 0))
    has_therm = int(features.get("has_thermal_keywords", 0))

    # 1. Folded / mobile street-scene receipt: high margin clutter OR non-GST receipt with background texture
    if (bg_std >= 28.0 or border_edge >= 0.035) and not has_gst:
        return {
            "document_type": "FOLDED_RECEIPT",
            "confidence": 0.88,
            "reason": f"Non-GST receipt with margin clutter (bg_std={bg_std:.1f}, border_edge={border_edge:.4f})",
        }

    # 2. Thermal receipt: tall aspect or thermal keywords without structured GST table
    if (aspect >= 1.85 and not has_gst) or (has_therm and bg_std < 28.0):
        return {
            "document_type": "THERMAL_RECEIPT",
            "confidence": 0.85,
            "reason": f"Thermal receipt profile (aspect={aspect:.2f}, has_therm={has_therm})",
        }

    # 3. Clean digital structured invoice: uniform white/clean background + near-zero skew
    if bg_std < 12.0 and skew < 0.6 and lap >= 150.0 and border_edge < 0.015:
        return {
            "document_type": "STRUCTURED_INVOICE",
            "confidence": 0.92,
            "reason": f"Uniform clean background (bg_std={bg_std:.1f}), skew={skew:.2f}deg",
        }

    # 4. Flat scan: low skew, moderate/low margin clutter
    if skew < 1.1 and bg_std < 28.0 and border_edge < 0.030:
        return {
            "document_type": "FLAT_SCAN",
            "confidence": 0.84,
            "reason": f"Low skew ({skew:.2f}deg) with flat scan margins (bg_std={bg_std:.1f})",
        }

    # 5. Mobile invoice photo: structured GST invoice with camera skew or lighting/margin variation
    return {
        "document_type": "MOBILE_INVOICE_PHOTO",
        "confidence": 0.82,
        "reason": f"Camera/skew invoice profile (skew={skew:.2f}deg, bg_std={bg_std:.1f}, has_gst={has_gst})",
    }
