"""Document-type-aware skew & preprocessing router."""

from typing import Any, Dict, Tuple

import numpy as np

from ml.src.preprocessing.perspective_corrector import deskew_image, four_point_perspective_warp


def select_preprocessing_route(
    img: np.ndarray,
    doc_type_info: Dict[str, Any],
    quality_info: Dict[str, Any],
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Select and apply document-type-appropriate preprocessing without harming clean docs."""
    doc_type = doc_type_info.get("document_type", "structured_photo")
    skew = abs(float(doc_type_info.get("skew_deg", 0.0) or 0.0))
    status = quality_info.get("status", "ACCEPTABLE")
    warnings = list(quality_info.get("capture_guidance", []))

    if doc_type == "clean_digital":
        return img, {"route": "original", "applied_skew_deg": 0.0, "warped": False, "warnings": warnings}

    if doc_type in ("structured_photo", "flat_scan"):
        if skew >= 0.6:
            deskewed, ang = deskew_image(img, min_angle=0.6, max_angle=15.0)
            return deskewed, {"route": "deskew_only", "applied_skew_deg": ang, "warped": False, "warnings": warnings}
        return img, {"route": "original", "applied_skew_deg": 0.0, "warped": False, "warnings": warnings}

    if doc_type == "folded_mobile_receipt":
        # Do not blindly apply Hough deskew on folded/crumpled receipts; try conservative 4-corner warp only
        warped_img, did_warp = four_point_perspective_warp(img, min_area_ratio=0.30)
        if did_warp:
            return warped_img, {"route": "perspective_only", "applied_skew_deg": 0.0, "warped": True, "warnings": warnings}
        if status in ("RETAKE_RECOMMENDED", "INSUFFICIENT_IMAGE_QUALITY"):
            warnings.append("Flatten folded receipt and ensure all edges are visible.")
        return img, {"route": "original_preserved", "applied_skew_deg": 0.0, "warped": False, "warnings": warnings}

    # thermal_receipt or fallback
    return img, {"route": "original", "applied_skew_deg": 0.0, "warped": False, "warnings": warnings}
