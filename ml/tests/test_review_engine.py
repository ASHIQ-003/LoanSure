"""Unit & integration tests for Phase 7 Explainable Review-Priority Engine."""

import json
from ml.src.review_engine.assessment_pipeline import ReviewPriorityEngine


def _base_extraction(status="PROCESSED", total=40000.0, arith="CONSISTENT", warnings=None):
    return {
        "document_id": "INV-001",
        "document_status": status,
        "invoice": {"number": {"value": "INV-001"}, "date": {"value": "2026-01-10"}},
        "financial_summary": {"grand_total": {"value": total}},
        "validation": {"arithmetic_status": arith, "warnings": warnings or []},
    }


def _assert_no_fraud_accusation(res):
    blob = json.dumps(res).lower()
    assert "fraud" not in blob
    assert res["final_decision"] == "PENDING"


def test_aligned_purchase_no_immediate_flag():
    eng = ReviewPriorityEngine()
    res = eng.assess(
        "LOAN-1", "BEN-001", "INV-001",
        _base_extraction(),
        [{"predicted_category": "machinery_equipment", "abstained": False}],
        [{"status": "ALIGNED", "purchase_description": "Industrial sewing machine", "budget_validation": {"status": "WITHIN_LINE_BUDGET", "scope": "LINE:P1", "warnings": []}}],
        {"status": "NO_MATCH_FOUND"},
        ocr_confidence=0.94,
    )
    assert res["review_status"] == "NO_IMMEDIATE_REVIEW_FLAG"
    assert res["priority"] == "PRIORITY_3"
    _assert_no_fraud_accusation(res)


def test_unmatched_purchase_priority_2():
    eng = ReviewPriorityEngine()
    res = eng.assess(
        "LOAN-1", "BEN-001", "INV-002",
        _base_extraction(total=30000.0),
        [{"predicted_category": "machinery_equipment", "abstained": False}],
        [{"status": "NOT_MATCHED_TO_PROVIDED_PLAN", "purchase_description": "LED Smart TV", "matching_signals": ["No support in plan"], "budget_validation": {"status": "WITHIN_OVERALL_BUDGET", "scope": "OVERALL_PROJECT", "warnings": []}}],
        {"status": "NO_MATCH_FOUND"},
        ocr_confidence=0.95,
    )
    assert res["review_status"] == "PURPOSE_MISMATCH_REVIEW"
    assert res["priority"] == "PRIORITY_2"
    assert res["human_review_required"] is True
    _assert_no_fraud_accusation(res)


def test_poor_ocr_and_unknown_product():
    eng = ReviewPriorityEngine()
    res = eng.assess(
        "LOAN-1", "BEN-001", "INV-003",
        _base_extraction(),
        [{"predicted_category": "unknown_unclear", "abstained": True, "explanation": "Unclear item"}],
        [{"status": "INSUFFICIENT_INFORMATION", "purchase_description": "Misc item", "matching_signals": ["Generic"], "budget_validation": {"status": "INSUFFICIENT_BUDGET_INFO", "warnings": []}}],
        {"status": "NO_MATCH_FOUND"},
        ocr_confidence=0.45,
    )
    assert "DOCUMENT_VALIDATION_REVIEW" in res["review_flags"]
    assert "ADDITIONAL_INFORMATION_REQUIRED" in res["review_flags"]
    _assert_no_fraud_accusation(res)


def test_exact_and_near_duplicates_and_multiple_flags():
    eng = ReviewPriorityEngine()
    for dup_st in ("EXACT_DUPLICATE", "VISUAL_NEAR_DUPLICATE"):
        res = eng.assess(
            "LOAN-1", "BEN-001", "INV-DUP",
            _base_extraction(arith="DISCREPANCY_DETECTED", warnings=["Subtotal mismatch"]),
            [{"predicted_category": "machinery_equipment", "abstained": False}],
            [{"status": "NOT_MATCHED_TO_PROVIDED_PLAN", "purchase_description": "TV", "matching_signals": ["Unmatched"], "budget_validation": {"status": "EXCEEDS_OVERALL_BUDGET", "scope": "OVERALL_PROJECT", "warnings": ["Over budget"]}}],
            {"status": dup_st, "matched_document_id": "INV-OLD", "explanation": ["Hash match"]},
            ocr_confidence=0.92,
        )
        assert res["review_status"] == "POSSIBLE_DUPLICATE_REVIEW"
        assert res["priority"] == "PRIORITY_1"
        assert len(res["review_flags"]) >= 3
        _assert_no_fraud_accusation(res)


def test_processing_failed():
    eng = ReviewPriorityEngine()
    res = eng.assess(
        "LOAN-1", "BEN-001", "INV-BAD",
        _base_extraction(status="UNREADABLE_OR_EMPTY", total=None),
        [], [], {"status": "INSUFFICIENT_INFORMATION"}, ocr_confidence=0.0,
    )
    assert res["review_status"] == "PROCESSING_FAILED"
    assert res["human_review_required"] is True
    _assert_no_fraud_accusation(res)
