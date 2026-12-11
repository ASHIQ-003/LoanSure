"""Lightweight OpenCV + OCR-layout feature extractor for document routing."""

from typing import Any, Dict, List, Optional

import cv2
import numpy as np

from ml.src.document_quality.quality_assessor import estimate_skew_angle_cv
from ml.src.ocr.token_schema import OCRToken


def extract_routing_features(
    image_path: str,
    tokens: Optional[List[OCRToken]] = None,
) -> Dict[str, Any]:
    """Extract explainable geometric, texture, margin-clutter, and OCR-structure features."""
    img = cv2.imread(image_path)
    if img is None:
        return {"readable": False}

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    aspect = h / max(1, w)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    contrast_std = float(np.std(gray))
    brightness_mean = float(np.mean(gray))
    skew_deg = abs(float(estimate_skew_angle_cv(gray)))

    # Margin clutter & background uniformity (distinguishes WildReceipt photos from flat/clean GST)
    mh, mw = max(8, int(h * 0.10)), max(8, int(w * 0.10))
    border_pixels = np.concatenate([
        gray[:mh, :].ravel(),
        gray[-mh:, :].ravel(),
        gray[:, :mw].ravel(),
        gray[:, -mw:].ravel(),
    ])
    background_std = float(np.std(border_pixels))
    border_mean = float(np.mean(border_pixels))

    edges = cv2.Canny(gray, 50, 150)
    edge_density = float(np.mean(edges > 0))
    border_edges = np.concatenate([
        edges[:mh, :].ravel(),
        edges[-mh:, :].ravel(),
        edges[:, :mw].ravel(),
        edges[:, -mw:].ravel(),
    ])
    border_edge_density = float(np.mean(border_edges > 0))

    # OCR layout & keyword signals (if pre-OCR or post-det tokens are available)
    n_tokens = len(tokens) if tokens else 0
    has_gst_keywords = 0
    has_thermal_keywords = 0
    avg_ocr_conf = 0.0
    if tokens:
        full_txt = " ".join(t.text.lower() for t in tokens)
        gst_hits = sum(1 for k in ("tax invoice", "gstin", "hsn", "cgst", "sgst", "igst", "invoice no", "invoice date") if k in full_txt)
        has_gst_keywords = int(gst_hits >= 2)
        has_thermal_keywords = int(any(k in full_txt for k in ("cash memo", "pos", "receipt", "thank you", "visit again")) and gst_hits < 2)
        avg_ocr_conf = float(sum(t.confidence for t in tokens) / max(1, n_tokens))

    return {
        "readable": True,
        "width": int(w),
        "height": int(h),
        "aspect_ratio": round(aspect, 4),
        "skew_deg": round(skew_deg, 3),
        "laplacian_var": round(lap_var, 2),
        "contrast_std": round(contrast_std, 2),
        "brightness_mean": round(brightness_mean, 2),
        "background_std": round(background_std, 2),
        "border_mean": round(border_mean, 2),
        "edge_density": round(edge_density, 5),
        "border_edge_density": round(border_edge_density, 5),
        "n_tokens": n_tokens,
        "has_gst_keywords": has_gst_keywords,
        "has_thermal_keywords": has_thermal_keywords,
        "avg_ocr_conf": round(avg_ocr_conf, 4),
    }
