# LoanTrack Phase 11 — Document Image Quality & Capture Guidance Report

**Date:** 2026-12-11  
**Module:** `ml/src/document_quality/` (`quality_assessor.py`, `capture_guidance.py`)  
**Unit Tests:** `ml/tests/test_phase11_mobile.py`

## 1. Quality Metrics Implemented
`assess_image_quality(image_path: str)` computes lightweight OpenCV image-quality indicators on CPU:
- **Image resolution** (width, height, minimum dimension check against `400 px`).
- **Sharpness / blur** (Laplacian variance).
- **Contrast** (grayscale standard deviation).
- **Exposure / brightness** (mean grayscale intensity for underexposure/glare).
- **Skew angle** (`estimate_skew_angle_cv` via Canny edges + `cv2.HoughLinesP` median horizontal line angle in `[-20°, +20°]`).

## 2. Document Quality Statuses (Non-Fraud Signals)
Returned statuses strictly reflect capture/legibility conditions—never beneficiary risk or fraud:
- `ACCEPTABLE`: Image meets resolution, sharpness, contrast, exposure, and alignment thresholds.
- `NEEDS_PREPROCESSING`: Readable image with detectable skew or mild contrast/lighting issues suited for deskewing/enhancement.
- `RETAKE_RECOMMENDED`: Significant blur, glare, or severe skew where a clearer retake is advisable.
- `INSUFFICIENT_IMAGE_QUALITY`: Unreadable file or severely degraded/low-resolution image.

## 3. Frontend-Facing Capture Guidance
`generate_capture_guidance(issues)` maps detected conditions to actionable user prompts (e.g., move closer for low resolution, hold camera steady for blur, improve lighting/avoid flash glare for exposure issues, align document straight for skew). It never claims to reconstruct missing information.
