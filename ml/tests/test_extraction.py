"""Unit tests for LoanTrack Phase 3 invoice & line-item extraction pipeline."""

from ml.src.extraction.extraction_pipeline import extract_invoice_from_ocr
from ml.src.ocr.token_schema import OCRToken, PageOCRResult


def _tok(tid: str, page: int, text: str, x1: float, y1: float, x2: float, y2: float, conf: float = 0.95, order: int = 0) -> OCRToken:
    return OCRToken(
        token_id=tid,
        page_number=page,
        text=text,
        confidence=conf,
        x_min=x1,
        y_min=y1,
        x_max=x2,
        y_max=y2,
        reading_order=order,
    )


def test_clean_indian_gst_invoice():
    tokens = [
        _tok("t1", 1, "DEMO SEWING SUPPLIES", 50, 20, 300, 45),
        _tok("t2", 1, "GSTIN: 29ABCDE1234F1Z5", 50, 55, 280, 75),
        _tok("t3", 1, "Invoice No:", 400, 55, 500, 75),
        _tok("t4", 1, "INV-001", 510, 55, 600, 75),
        _tok("t5", 1, "Date:", 400, 85, 460, 105),
        _tok("t6", 1, "10/01/2026", 470, 85, 580, 105),
        # Table header
        _tok("t7", 1, "Description", 50, 140, 200, 165),
        _tok("t8", 1, "HSN", 250, 140, 300, 165),
        _tok("t9", 1, "Qty", 330, 140, 370, 165),
        _tok("t10", 1, "Rate", 400, 140, 460, 165),
        _tok("t11", 1, "Amount", 520, 140, 620, 165),
        # Row 1
        _tok("t12", 1, "Industrial Sewing Machine", 50, 180, 220, 205),
        _tok("t13", 1, "8452", 250, 180, 300, 205),
        _tok("t14", 1, "2", 335, 180, 360, 205),
        _tok("t15", 1, "20,000.00", 400, 180, 470, 205),
        _tok("t16", 1, "40,000.00", 520, 180, 620, 205),
        # Row 2
        _tok("t17", 1, "Cotton Fabric Rolls", 50, 220, 210, 245),
        _tok("t18", 1, "5208", 250, 220, 300, 245),
        _tok("t19", 1, "5", 335, 220, 360, 245),
        _tok("t20", 1, "1,000.00", 400, 220, 470, 245),
        _tok("t21", 1, "5,000.00", 520, 220, 620, 245),
        # Totals
        _tok("t22", 1, "Subtotal", 400, 280, 480, 305),
        _tok("t23", 1, "45,000.00", 520, 280, 620, 305),
        _tok("t24", 1, "Grand Total", 400, 320, 490, 345),
        _tok("t25", 1, "Rs. 45,000.00", 520, 320, 640, 345),
    ]
    res = extract_invoice_from_ocr([PageOCRResult(1, 800, 600, tokens)], "doc_clean", remaining_budget=50000.0)
    assert res["document_status"] == "PROCESSED"
    assert res["supplier"]["name"]["value"] == "DEMO SEWING SUPPLIES"
    assert res["supplier"]["gstin"]["value"] == "29ABCDE1234F1Z5"
    assert res["invoice"]["number"]["value"] == "INV-001"
    assert res["invoice"]["date"]["value"] == "2026-01-10"
    assert len(res["line_items"]) == 2
    assert res["line_items"][0]["description"] == "Industrial Sewing Machine"
    assert res["line_items"][0]["hsn_sac"] == "8452"
    assert res["line_items"][0]["quantity"] == 2.0
    assert res["line_items"][0]["line_total"] == 40000.0
    assert res["financial_summary"]["grand_total"]["value"] == 45000.0
    assert res["validation"]["arithmetic_status"] == "CONSISTENT"
    assert res["validation"]["budget_status"] == "WITHIN_BUDGET"


def test_wrapped_description_and_duplicate_rows():
    tokens = [
        _tok("t1", 1, "ABC TOOLS", 50, 20, 200, 45),
        _tok("t2", 1, "Item", 50, 100, 150, 125),
        _tok("t3", 1, "Qty", 300, 100, 340, 125),
        _tok("t4", 1, "Amount", 450, 100, 530, 125),
        # Item 1 + wrapped line
        _tok("t5", 1, "Heavy Duty Cutting", 50, 140, 200, 165),
        _tok("t6", 1, "1", 310, 140, 330, 165),
        _tok("t7", 1, "1200.00", 450, 140, 530, 165),
        _tok("t8", 1, "Table Steel Frame", 50, 170, 200, 195),
        # Duplicate row
        _tok("t9", 1, "Heavy Duty Cutting", 50, 210, 200, 235),
        _tok("t10", 1, "1", 310, 210, 330, 235),
        _tok("t11", 1, "1200.00", 450, 210, 530, 235),
    ]
    res = extract_invoice_from_ocr([PageOCRResult(1, 800, 600, tokens)], "doc_wrap")
    assert len(res["line_items"]) == 2
    assert res["line_items"][0]["description"] == "Heavy Duty Cutting Table Steel Frame"
    assert res["line_items"][1]["description"] == "Heavy Duty Cutting"


def test_thermal_receipt_headerless_layout():
    tokens = [
        _tok("t1", 1, "SUNRISE HARDWARE", 40, 20, 250, 45),
        _tok("t2", 1, "MG ROAD BENGALURU", 40, 50, 250, 75),
        _tok("t3", 1, "Date: 15-03-2026", 40, 80, 220, 105),
        _tok("t4", 1, "Bill No: T-881", 40, 110, 200, 135),
        _tok("t5", 1, "Tailoring Scissors", 40, 150, 200, 175),
        _tok("t6", 1, "350.00", 260, 150, 330, 175),
        _tok("t7", 1, "Thread Spools", 40, 185, 190, 210),
        _tok("t8", 1, "200.00", 260, 185, 330, 210),
        _tok("t9", 1, "Total", 40, 230, 120, 255),
        _tok("t10", 1, "550.00", 260, 230, 330, 255),
    ]
    res = extract_invoice_from_ocr([PageOCRResult(1, 400, 350, tokens)], "doc_thermal")
    assert res["invoice"]["number"]["value"] == "T-881"
    assert res["invoice"]["date"]["value"] == "2026-03-15"
    assert len(res["line_items"]) == 2
    assert res["financial_summary"]["grand_total"]["value"] == 550.0


def test_incorrect_arithmetic_and_budget_exceeded_do_not_alter_values():
    tokens = [
        _tok("t1", 1, "BAD MATH TRADERS", 50, 20, 250, 45),
        _tok("t2", 1, "Item", 50, 100, 150, 125),
        _tok("t3", 1, "Qty", 250, 100, 290, 125),
        _tok("t4", 1, "Rate", 340, 100, 390, 125),
        _tok("t5", 1, "Amount", 450, 100, 530, 125),
        _tok("t6", 1, "Overlock Machine", 50, 140, 200, 165),
        _tok("t7", 1, "2", 260, 140, 280, 165),
        _tok("t8", 1, "10000.00", 340, 140, 410, 165),
        _tok("t9", 1, "25000.00", 450, 140, 530, 165),  # 2 * 10000 != 25000
        _tok("t10", 1, "Grand Total", 340, 200, 430, 225),
        _tok("t11", 1, "25000.00", 450, 200, 530, 225),
    ]
    res = extract_invoice_from_ocr([PageOCRResult(1, 800, 400, tokens)], "doc_bad_math", remaining_budget=20000.0)
    assert res["line_items"][0]["line_total"] == 25000.0  # Value preserved, not altered!
    assert res["validation"]["arithmetic_status"] == "DISCREPANCY_DETECTED"
    assert res["validation"]["budget_status"] == "EXCEEDS_REMAINING_BUDGET"
    assert len(res["validation"]["warnings"]) >= 2


def test_missing_fields_and_multipage_and_empty():
    empty_res = extract_invoice_from_ocr([PageOCRResult(1, 800, 600, [])], "doc_empty")
    assert empty_res["document_status"] == "UNREADABLE_OR_EMPTY"
    assert empty_res["supplier"]["name"]["value"] is None

    p1 = PageOCRResult(1, 800, 600, [
        _tok("p1_1", 1, "MULTI PAGE VENDOR", 50, 20, 250, 45, conf=0.52),
        _tok("p1_2", 1, "Item", 50, 100, 150, 125),
        _tok("p1_3", 1, "Amount", 450, 100, 530, 125),
        _tok("p1_4", 1, "Bobbin Case", 50, 140, 180, 165, conf=0.55),
        _tok("p1_5", 1, "500.00", 450, 140, 530, 165, conf=0.55),
    ])
    p2 = PageOCRResult(2, 800, 600, [
        _tok("p2_1", 2, "Item", 50, 100, 150, 125),
        _tok("p2_2", 2, "Amount", 450, 100, 530, 125),
        _tok("p2_3", 2, "Needles Pack", 50, 140, 180, 165),
        _tok("p2_4", 2, "300.00", 450, 140, 530, 165),
        _tok("p2_5", 2, "Grand Total", 340, 200, 430, 225),
        _tok("p2_6", 2, "800.00", 450, 200, 530, 225),
    ])
    mp_res = extract_invoice_from_ocr([p1, p2], "doc_mp")
    assert mp_res["page_count"] == 2
    assert len(mp_res["line_items"]) == 2
    assert mp_res["invoice"]["number"]["value"] is None  # Missing field stays None
    assert mp_res["financial_summary"]["grand_total"]["value"] == 800.0
