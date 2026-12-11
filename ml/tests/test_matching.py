"""Unit tests for LoanTrack Phase 5 Loan-Purpose Matching & Budget Validation."""

from ml.src.matching.inference import LoanPurposeMatcher


TAILORING_PLAN = {
    "loan_id": "DEMO-001",
    "approved_activity": "Tailoring business",
    "approved_expense_lines": [
        {
            "line_id": "PLAN-001",
            "description": "Industrial sewing machines",
            "category": "machinery_equipment",
            "approved_amount": 50000,
            "restrictions": ["no domestic consumer electronics"],
        },
        {
            "line_id": "PLAN-002",
            "description": "Fabric and raw materials",
            "category": "raw_materials_inventory",
            "approved_amount": 30000,
            "restrictions": [],
        },
    ],
}


def test_aligned_within_budget():
    matcher = LoanPurposeMatcher()
    res = matcher.assess_purchase(
        TAILORING_PLAN,
        {
            "document_id": "INV-001",
            "line_item_id": "ITEM-001",
            "description": "Industrial sewing machine 550W",
            "amount": 40000,
            "predicted_category": "machinery_equipment",
            "classification_confidence": 0.91,
            "ocr_confidence": 0.94,
        },
    )
    assert res["status"] == "ALIGNED"
    assert res["matched_expense_line"] == "PLAN-001"
    assert res["budget_validation"]["status"] == "WITHIN_LINE_BUDGET"
    assert res["budget_validation"]["remaining_after"] == 10000.0


def test_same_item_different_approved_plans():
    matcher = LoanPurposeMatcher()
    tv_item = {
        "document_id": "INV-002",
        "line_item_id": "ITEM-001",
        "description": "LED Smart Television 43 inch",
        "amount": 30000,
        "predicted_category": "machinery_equipment",
        "classification_confidence": 0.65,
        "ocr_confidence": 0.95,
    }
    res_tailor = matcher.assess_purchase(TAILORING_PLAN, tv_item)
    assert res_tailor["status"] == "NOT_MATCHED_TO_PROVIDED_PLAN"

    signage_plan = {
        "loan_id": "DEMO-002",
        "approved_activity": "Digital signage shop",
        "approved_expense_lines": [
            {
                "line_id": "EL-1",
                "description": "Commercial display television and digital signage screens",
                "category": "machinery_equipment",
                "approved_amount": 60000,
                "restrictions": [],
            }
        ],
    }
    res_signage = matcher.assess_purchase(signage_plan, tv_item)
    assert res_signage["status"] == "ALIGNED"


def test_insufficient_info_and_overall_budget_scope():
    matcher = LoanPurposeMatcher()
    res_low_ocr = matcher.assess_purchase(
        TAILORING_PLAN,
        {
            "document_id": "INV-003",
            "line_item_id": "ITEM-001",
            "description": "Cotton fabric rolls 100m",
            "amount": 10000,
            "predicted_category": "raw_materials_inventory",
            "classification_confidence": 0.90,
            "ocr_confidence": 0.45,
        },
    )
    assert res_low_ocr["status"] == "INSUFFICIENT_INFORMATION"
    assert res_low_ocr["human_review_required"] is True

    overall_plan = {
        "loan_id": "DEMO-003",
        "approved_activity": "Tailoring business",
        "overall_approved_budget": 100000,
        "overall_previously_verified": 85000,
        "approved_expense_lines": [
            {"line_id": "L1", "description": "Fabric and raw materials", "category": "raw_materials_inventory"}
        ],
    }
    res_over = matcher.assess_purchase(
        overall_plan,
        {
            "document_id": "INV-004",
            "line_item_id": "ITEM-001",
            "description": "Cotton fabric rolls 100m",
            "amount": 25000,
            "predicted_category": "raw_materials_inventory",
            "classification_confidence": 0.92,
            "ocr_confidence": 0.95,
        },
    )
    assert res_over["status"] == "ALIGNED"
    assert res_over["budget_validation"]["scope"] == "OVERALL_PROJECT"
    assert res_over["budget_validation"]["status"] == "EXCEEDS_OVERALL_BUDGET"
    assert res_over["human_review_required"] is True
