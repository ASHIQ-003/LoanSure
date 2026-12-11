"""Document boundary detection, perspective correction, and deskewing."""

from typing import Optional, Tuple

import cv2
import numpy as np

from ml.src.document_quality.quality_assessor import estimate_skew_angle_cv


def _order_points(pts: np.ndarray) -> np.ndarray:
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def four_point_perspective_warp(img: np.ndarray, min_area_ratio: float = 0.25) -> Tuple[np.ndarray, bool]:
    """
    Attempt 4-corner document boundary detection & perspective warp.
    If no reliable 4-corner boundary is found, preserve original image safely.
    """
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blur, 50, 150)

    cnts, _ = cv2.findContours(edged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnts = sorted(cnts, key=cv2.contourArea, reverse=True)[:5]

    for c in cnts:
        area = cv2.contourArea(c)
        if area < min_area_ratio * (h * w):
            continue
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4:
            rect = _order_points(approx.reshape(4, 2).astype("float32"))
            (tl, tr, br, bl) = rect
            max_w = int(max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl)))
            max_h = int(max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl)))
            if max_w < 200 or max_h < 200:
                continue
            dst = np.array([[0, 0], [max_w - 1, 0], [max_w - 1, max_h - 1], [0, max_h - 1]], dtype="float32")
            M = cv2.getPerspectiveTransform(rect, dst)
            warped = cv2.warpPerspective(img, M, (max_w, max_h))
            return warped, True

    return img, False


def deskew_image(img: np.ndarray, min_angle: float = 0.6, max_angle: float = 15.0) -> Tuple[np.ndarray, float]:
    """Rotate image by -skew_angle if dominant skew is within [min_angle, max_angle]."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    angle = estimate_skew_angle_cv(gray)
    if abs(angle) < min_angle or abs(angle) > max_angle:
        return img, 0.0
    h, w = img.shape[:2]
    center = (w / 2.0, h / 2.0)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return rotated, angle
