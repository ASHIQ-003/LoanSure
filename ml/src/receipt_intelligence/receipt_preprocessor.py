"""Conservative folded/curved receipt preprocessing (no blind Hough deskew)."""

from typing import Any, Dict, List, Tuple

import cv2
import numpy as np

from ml.src.preprocessing.image_enhancer import apply_clahe
from ml.src.preprocessing.perspective_corrector import four_point_perspective_warp


def preprocess_receipt_image(img: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Apply safe perspective/lighting normalization for folded receipts; never aggressively warp."""
    ops: List[str] = []
    warnings: List[str] = []
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    contrast_std = float(np.std(gray))
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # 1. Conservative 4-corner perspective warp only when clean receipt boundary >= 35% area
    proc, did_warp = four_point_perspective_warp(img, min_area_ratio=0.35)
    if did_warp:
        ops.append("four_point_perspective_warp")
    else:
        ops.append("preserve_original_geometry")

    # 2. Gentle CLAHE luminance equalization ONLY if contrast is low (< 38)
    if contrast_std < 38.0:
        proc = apply_clahe(proc, clip_limit=1.8)
        ops.append("clahe_luminance_1.8")

    if lap_var < 60.0:
        warnings.append("Receipt photograph appears blurry; retake recommended if items are unreadable.")

    return proc, {
        "preprocessing_ops": ops,
        "warped": did_warp,
        "contrast_std": round(contrast_std, 2),
        "laplacian_var": round(lap_var, 2),
        "warnings": warnings,
    }
