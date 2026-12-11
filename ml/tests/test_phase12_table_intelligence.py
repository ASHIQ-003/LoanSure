"""Phase 12 unit tests for document routing, table reconstruction, numeric extraction & validation."""

import numpy as np

from ml.src.ocr.token_schema import OCRToken, PageOCRResult
from ml.src.table_intelligence.document_router import classify_document_type
from ml.src.table_intelligence.row_validator import validate_line_item_arithmetic
from ml.src.table_intelligence.skew_router import select_preprocessing_route
from ml.src.table_intelligence.table_pipeline import extract_table_v3


def _tok(tid: int, text: str, x1: float, y1: float, x2: float, y2: float, conf: float = 0.96) -> OCRToken:
    return OCRToken(
        token_id=f"p1_t{tid}",
        page_number=1,
        text=text,
        confidence=conf,
        x_min=x1,
        y_min=y1,
        x_max=x2,
        y_max=y2,
        reading_order=tid,
    )


def test_document_and_skew_routing():
    q_clean = {"status": "ACCEPTABLE", "issues": [], "capture_guidance": [], "metrics": {"width": 1000, "height": 1400, "skew_deg": 0.2, "laplacian_var": 300.0, "contrast_std": 55.0}}
    rt_clean = classify_document_type(q_clean)
    assert rt_clean["document_type"] == "clean_digital"

    img = np.full((200, 200, 3), 255, dtype=np.uint8)
    out_img, meta = select_preprocessing_route(img, rt_clean, q_clean)
    assert meta["route"] == "original"
    assert out_img.shape == img.shape

    q_folded = {"status": "RETAKE_RECOMMENDED", "issues": ["LOW_CONTRAST"], "capture_guidance": ["Improve lighting."], "metrics": {"width": 500, "height": 1200, "skew_deg": 3.2, "laplacian_var": 90.0, "contrast_std": 22.0}}
    rt_folded = classify_document_type(q_folded)
    assert rt_folded["document_type"] == "folded_mobile_receipt"
    _, meta_folded = select_preprocessing_route(img, rt_folded, q_folded)
    assert meta_folded["route"] in ("perspective_only", "original_preserved")


def test_v3_table_reconstruction_wrapped_and_unit_qty_fix():
    tokens = [
        # Header
        _tok(1, "Description", 60, 100, 180, 120),
        _tok(2, "Qty", 300, 100, 340, 120),
        _tok(3, "Unit", 370, 100, 410, 120),
        _tok(4, "Rate", 450, 100, 500, 120),
        _tok(5, "GST %", 540, 100, 590, 120),
        _tok(6, "Amount", 640, 100, 720, 120),
        # Row 1: qty placed near Unit column ("1"), wrapped description on next line
        _tok(7, "Industrial Sewing Machine", 60, 140, 260, 160),
        _tok(8, "1", 375, 140, 395, 160),
        _tok(9, "40,000.00", 445, 140, 515, 160),
        _tok(10, "18", 550, 140, 575, 160),
        _tok(11, "40,000.00", 640, 140, 720, 160),
        # Wrapped continuation line
        _tok(12, "550W Heavy Duty", 60, 165, 200, 185),
        # Footer
        _tok(13, "Grand Total", 60, 220, 160, 240),
        _tok(14, "47,200.00", 640, 220, 720, 240),
    ]
    page = PageOCRResult(page_number=1, width=800, height=1000, tokens=tokens)
    items = extract_table_v3([page], "TEST-V3")
    assert len(items) == 1
    it = items[0]
    assert "Industrial Sewing Machine 550W Heavy Duty" == it["description"]
    assert it["quantity"] == 1.0
    assert it["unit_price"] == 40000.0
    assert it["tax_pct"] == 18.0
    assert it["line_total"] == 40000.0
    assert it["row_validation"]["status"] == "CONSISTENT"


def test_row_validator_preserves_mismatch():
    item = {"quantity": 2.0, "unit_price": 500.0, "line_total": 1200.0, "discount": 0.0, "tax_amount": 0.0}
    res = validate_line_item_arithmetic(item)
    assert res["status"] == "ARITHMETIC_MISMATCH"
    assert item["line_total"] == 1200.0
