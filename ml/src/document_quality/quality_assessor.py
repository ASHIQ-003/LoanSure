"""Document image quality assessment (resolution, sharpness, contrast, exposure, skew)."""

from typing import Any, Dict, List

import cv2
import numpy as np

from ml.src.document_quality.capture_guidance import generate_capture_guidance


def estimate_skew_angle_cv(gray: np.ndarray) -> float:
    """Estimate dominant text/document skew angle in degrees using Canny + Hough/minAreaRect."""
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180.0, threshold=80, minLineLength=max(40, gray.shape[1] // 8), maxLineGap=15)
    angles = []
    if lines is not None:
        for ln in np.reshape(lines, (-1, 4))[:100]:
            x1, y1, x2, y2 = int(ln[0]), int(ln[1]), int(ln[2]), int(ln[3])
            dx, dy = x2 - x1, y2 - y1
            if abs(dx) > abs(dy) and abs(dx) > 20:
                ang = float(np.degrees(np.arctan2(dy, dx)))
                if -20.0 <= ang <= 20.0:
                    angles.append(ang)
    if not angles:
        return 0.0
    return round(float(np.median(angles)), 2)


def assess_image_quality(image_path: str) -> Dict[str, Any]:
    img = cv2.imread(image_path)
    if img is None:
        return {
            "status": "INSUFFICIENT_IMAGE_QUALITY",
            "metrics": {},
            "issues": ["UNREADABLE_IMAGE"],
            "capture_guidance": ["Retake the photograph; the uploaded image could not be decoded."],
        }

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Metrics
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    contrast_std = float(gray.std())
    mean_brightness = float(gray.mean())
    glare_ratio = float(np.mean(gray >= 250))
    dark_ratio = float(np.mean(gray <= 25))
    skew_deg = estimate_skew_angle_cv(gray)

    issues: List[str] = []
    if min(w, h) < 450:
        issues.append("LOW_RESOLUTION")
    if lap_var < 60.0:
        issues.append("BLURRY_IMAGE")
    if contrast_std < 28.0:
        issues.append("LOW_CONTRAST")
    if glare_ratio > 0.35 and mean_brightness > 215.0:
        issues.append("OVEREXPOSED_OR_GLARE")
    if mean_brightness < 55.0 or dark_ratio > 0.50:
        issues.append("UNDEREXPOSED_OR_DARK")
    if abs(skew_deg) >= 1.5:
        issues.append("SKEWED_OR_TILTED")

    if min(w, h) < 200 or lap_var < 15.0:
        status = "INSUFFICIENT_IMAGE_QUALITY"
    elif "BLURRY_IMAGE" in issues and "LOW_RESOLUTION" in issues:
        status = "RETAKE_RECOMMENDED"
    elif issues:
        status = "NEEDS_PREPROCESSING"
    else:
        status = "ACCEPTABLE"

    return {
        "status": status,
        "metrics": {
            "width": w,
            "height": h,
            "sharpness_laplacian_var": round(lap_var, 2),
            "contrast_std": round(contrast_std, 2),
            "mean_brightness": round(mean_brightness, 2),
            "glare_ratio": round(glare_ratio, 4),
            "skew_angle_deg": skew_deg,
        },
        "issues": issues,
        "capture_guidance": generate_capture_guidance(issues),
    }
