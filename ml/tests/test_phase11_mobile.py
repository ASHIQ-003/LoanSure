"""Unit tests for Phase 11 document image quality, capture guidance, and preprocessing."""

from pathlib import Path

import cv2
import numpy as np

from ml.src.document_quality.quality_assessor import assess_image_quality
from ml.src.preprocessing.image_enhancer import apply_clahe, apply_upscale, to_grayscale_bgr
from ml.src.preprocessing.perspective_corrector import deskew_image, four_point_perspective_warp


def test_quality_assessment_and_capture_guidance(tmp_path: Path):
    # Blurry dark small image -> INSUFFICIENT_IMAGE_QUALITY / capture guidance
    small_dark = np.zeros((150, 150, 3), dtype=np.uint8) + 20
    p_bad = tmp_path / "bad.jpg"
    cv2.imwrite(str(p_bad), small_dark)
    q_bad = assess_image_quality(str(p_bad))
    assert q_bad["status"] == "INSUFFICIENT_IMAGE_QUALITY"
    assert "LOW_RESOLUTION" in q_bad["issues"]
    assert len(q_bad["capture_guidance"]) >= 1

    # Acceptable sharp high-res image
    p_good = Path("ml/data/test_invoice.png")
    if p_good.exists():
        q_good = assess_image_quality(str(p_good))
        assert q_good["status"] in ("ACCEPTABLE", "NEEDS_PREPROCESSING")
        assert q_good["metrics"]["width"] == 800


def test_preprocessing_and_deskew_preserve_dimensions(tmp_path: Path):
    img = np.full((600, 800, 3), 255, dtype=np.uint8)
    cv2.line(img, (50, 200), (750, 230), (0, 0, 0), 3)  # ~2.4 deg skew
    rot, ang = deskew_image(img)
    assert rot.shape == img.shape
    assert abs(ang) > 1.0

    # Safe fallback when no 4-corner doc contour exists
    warped, found = four_point_perspective_warp(img)
    assert found is False
    assert warped.shape == img.shape

    assert to_grayscale_bgr(img).shape == img.shape
    assert apply_clahe(img).shape == img.shape
    assert apply_upscale(np.zeros((300, 400, 3), dtype=np.uint8)).shape[1] >= 800
