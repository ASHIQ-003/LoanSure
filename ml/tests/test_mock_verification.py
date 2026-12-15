"""Member 5 - standalone tests for the verification module, using mock loan + ML payloads.

No backend, database or ML model is needed. Run either way:

    python ml/tests/test_mock_verification.py            # plain runner, prints PASS/FAIL
    python ml/tests/test_mock_verification.py --demo     # also prints each scenario's recommendation
    pytest ml/tests/test_mock_verification.py -v

When Member 3 / Member 4 finalise their schemas, only ml/src/verification/adapters.py (the alias
tables) should need editing; if a field is renamed here, update make_loan()/make_ml() below too.
"""

import copy
import json
import sys
import traceback
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

# Make `ml.src...` importable when run directly (repo root = two levels above ml/tests).
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ml.src.verification import VerificationConfig, verify_submission  # noqa: E402
from ml.src.verification.adapters import normalize_loan, normalize_ml_result  # noqa: E402
from ml.src.verification.audit_log import GENESIS_HASH, verify_audit_chain  # noqa: E402
from ml.src.verification.formatting import format_inr  # noqa: E402
from ml.src.verification.utilisation import calculate_utilisation  # noqa: E402

APPROVE, REVIEW, REJECT = "RECOMMEND_APPROVE", "FLAG_FOR_REVIEW", "RECOMMEND_REJECT"


# ----------------------------------------------------------------------------- mock payload builders
def make_loan(**overrides):
    """Healthy tailoring loan: Rs 1,00,000 sanctioned, Rs 40,000 already used, Rs 25,000 now submitted."""
    base = {
        "loan_id": "LN-2026-0001",
        "beneficiary_id": "BEN-001",
        "approved_purposes": ["Tailoring unit setup"],
        "approved_categories": ["machinery_equipment", "raw_materials_inventory", "tools_accessories"],
        "sanctioned_amount": 100000,
        "prior_utilised_amount": 40000,
        "submitted_amount": 25000,
        "submission_id": "SUB-003",
        "submission_date": "2026-12-10",
        "required_documents": ["invoice", "photo"],
        "submitted_documents": ["invoice", "photo"],
        "prior_submissions": [
            {"submission_id": "SUB-001", "amount": 15000, "date": "2026-10-01",
             "invoice_number": "INV-1001", "supplier": "Sri Murugan Traders"},
            {"submission_id": "SUB-002", "amount": 25000, "date": "2026-11-05",
             "invoice_number": "INV-2044", "supplier": "Lakshmi Textiles"},
        ],
    }
    base.update(overrides)
    return base


def make_ml(**overrides):
    """Confident, clean ML result whose two items match the approved categories."""
    base = {
        "document_id": "DOC-003",
        "document_type": "invoice",
        "invoice_number": "INV-3010",
        "invoice_date": "2026-12-09",
        "supplier_name": "Chennai Sewing Mart",
        "invoice_total": 25000,
        "ml_confidence": 0.93,
        "ocr_confidence": 0.95,
        "items": [
            {"description": "Industrial sewing machine 550W", "category": "machinery_equipment",
             "amount": 20000, "confidence": 0.95},
            {"description": "Cotton fabric rolls", "category": "raw_materials_inventory",
             "amount": 5000, "confidence": 0.90},
        ],
        "duplicate_status": "NO_MATCH_FOUND",
        "suspicious_score": 0.05,
    }
    base.update(overrides)
    return base


TV_ITEM = {"description": "LED Smart TV 55 inch", "category": "consumer_electronics", "amount": 25000, "confidence": 0.92}


def codes(result):
    return [f["code"] for f in result["risk_flags"]]


def flag(result, code):
    return next(f for f in result["risk_flags"] if f["code"] == code)


def status(result):
    return result["decision"]["status"]


# ----------------------------------------------------------------------------- 1. normal approval
def test_normal_approval():
    r = verify_submission(make_loan(), make_ml())
    assert status(r) == APPROVE, r["decision"]["reasons"]
    assert codes(r) == []
    u = r["utilisation"]
    assert (u["submitted_amount"], u["prior_utilised_amount"], u["total_utilised_amount"]) == (25000.0, 40000.0, 65000.0)
    assert (u["remaining_amount"], u["utilisation_percentage"], u["status"]) == (35000.0, 65.0, "VALID")
    assert r["purpose_check"]["status"] == "ALIGNED"
    assert r["decision"]["priority"] == "PRIORITY_3"
    assert any("65.00%" in reason for reason in r["decision"]["reasons"])


# ----------------------------------------------------------------------------- 2. purpose check
def test_purpose_check_is_case_insensitive():
    loan = make_loan(approved_categories=["Machinery Equipment"], approved_purposes=[])
    ml = make_ml(items=[{"description": "Overlock machine", "category": "MACHINERY_EQUIPMENT", "amount": 25000, "confidence": 0.9}])
    r = verify_submission(loan, ml)
    assert r["purpose_check"]["status"] == "ALIGNED"
    assert r["purpose_check"]["items"][0]["method"] == "category"
    # approved phrase found inside the description, different casing
    r2 = verify_submission(make_loan(approved_categories=[], approved_purposes=["SEWING MACHINE"]),
                           make_ml(items=[{"description": "industrial Sewing Machine 550W", "category": None, "amount": 25000}]))
    assert r2["purpose_check"]["items"][0]["status"] == "MATCH"


def test_purpose_mismatch_recommends_reject():
    r = verify_submission(make_loan(), make_ml(items=[TV_ITEM]))
    assert status(r) == REJECT
    assert r["purpose_check"]["status"] == "MISMATCH"
    assert flag(r, "PURPOSE_MISMATCH")["severity"] == "HIGH"
    assert any("LED Smart TV" in reason for reason in r["decision"]["reasons"])
    assert r["decision"]["priority"] == "PRIORITY_1"


def test_partial_purpose_mismatch_goes_to_review():
    items = make_ml()["items"][:1] + [{**TV_ITEM, "amount": 5000}]
    r = verify_submission(make_loan(), make_ml(items=items))
    assert status(r) == REVIEW
    assert r["purpose_check"]["status"] == "PARTIAL_MISMATCH"
    assert flag(r, "PURPOSE_MISMATCH")["severity"] == "MEDIUM"
    assert r["purpose_check"]["mismatch_share"] == 0.2


def test_unclassifiable_item_needs_review_not_reject():
    items = [{"description": "Misc item", "category": "unknown_unclear", "amount": 25000, "confidence": 0.3, "abstained": True}]
    r = verify_submission(make_loan(), make_ml(items=items))
    assert status(r) == REVIEW
    assert "PURPOSE_UNCLEAR" in codes(r)


# ----------------------------------------------------------------------------- 3. utilisation
def test_over_utilisation_recommends_reject():
    r = verify_submission(make_loan(prior_utilised_amount=90000), make_ml())
    u = r["utilisation"]
    assert u["status"] == "OVER_UTILISED"
    assert (u["total_utilised_amount"], u["remaining_amount"], u["excess_amount"], u["utilisation_percentage"]) == (115000.0, 0.0, 15000.0, 115.0)
    assert status(r) == REJECT
    assert "OVER_UTILISATION" in codes(r)


def test_utilisation_math_boundaries_and_precision():
    d = Decimal
    exact = calculate_utilisation(d("100000"), d("75000"), d("25000"))
    assert exact.status == "VALID" and exact.utilisation_percentage == 100.0 and exact.remaining_amount == 0
    within_tolerance = calculate_utilisation(d("100000"), d("75000"), d("25000.50"))     # Rs 0.50 over, tolerance Rs 1
    assert within_tolerance.status == "VALID"
    assert calculate_utilisation(d("100000"), d("75000"), d("25002")).status == "OVER_UTILISED"
    assert calculate_utilisation(d("100000"), d("75000"), d("25000.50"), VerificationConfig(amount_tolerance=0)).status == "OVER_UTILISED"
    precise = calculate_utilisation(d("1"), d("0.1"), d("0.2"))                          # float would give 0.30000000000000004
    assert precise.total_utilised_amount == d("0.3") and precise.utilisation_percentage == 30.0


def test_invalid_amounts_are_flagged_for_review():
    for bad in ("abc", -5000, 0, None):
        r = verify_submission(make_loan(submitted_amount=bad), make_ml(invoice_total=None))
        assert r["utilisation"]["status"] == "INVALID_AMOUNT", bad
        assert "INVALID_AMOUNT" in codes(r), bad
        assert status(r) == REVIEW, bad
        assert r["utilisation"]["utilisation_percentage"] is None
    r = verify_submission(make_loan(sanctioned_amount=0), make_ml())
    assert "INVALID_AMOUNT" in codes(r) and status(r) == REVIEW


def test_claimed_amount_must_agree_with_invoice_total():
    r = verify_submission(make_loan(), make_ml(invoice_total=40000))
    assert "AMOUNT_MISMATCH_WITH_DOCUMENT" in codes(r) and status(r) == REVIEW
    ok = verify_submission(make_loan(), make_ml(invoice_total=25400))                    # 1.6% apart, inside 2% tolerance
    assert "AMOUNT_MISMATCH_WITH_DOCUMENT" not in codes(ok)


# ----------------------------------------------------------------------------- 4. missing documents
def test_missing_documents_flag_for_review():
    r = verify_submission(make_loan(submitted_documents=["invoice"]), make_ml())
    assert status(r) == REVIEW
    assert flag(r, "MISSING_DOCUMENTS")["evidence"]["missing"] == ["photo"]
    assert any("photo" in step for step in r["decision"]["next_steps"])


# ----------------------------------------------------------------------------- 5. ML confidence
def test_low_ml_confidence_flags_for_review():
    r = verify_submission(make_loan(), make_ml(ml_confidence=0.55))
    assert status(r) == REVIEW and "LOW_ML_CONFIDENCE" in codes(r)
    borderline = verify_submission(make_loan(), make_ml(ml_confidence=0.75))
    assert status(borderline) == APPROVE and flag(borderline, "BORDERLINE_ML_CONFIDENCE")["severity"] == "LOW"
    assert any(reason.startswith("Note:") for reason in borderline["decision"]["reasons"])


def test_low_confidence_downgrades_ml_based_reject_but_not_rule_based_reject():
    mismatch = verify_submission(make_loan(), make_ml(items=[TV_ITEM], ml_confidence=0.55))
    assert status(mismatch) == REVIEW
    assert mismatch["decision"]["downgraded_flags"] == ["PURPOSE_MISMATCH"]
    assert any("sent to an officer instead" in reason for reason in mismatch["decision"]["reasons"])
    over = verify_submission(make_loan(prior_utilised_amount=90000), make_ml(ml_confidence=0.55))
    assert status(over) == REJECT and over["decision"]["downgraded_flags"] == []


def test_missing_ml_result_goes_to_review():
    r = verify_submission(make_loan(), None)
    assert status(r) == REVIEW
    assert "ML_RESULT_MISSING" in codes(r) and "NO_PURCHASE_ITEMS" not in codes(r)
    assert any("ML/document-intelligence result missing" in w for w in r["input_warnings"])


def test_unreadable_document_goes_to_review():
    r = verify_submission(make_loan(), make_ml(document_status="UNREADABLE_OR_EMPTY", items=[]))
    assert status(r) == REVIEW and "ML_PROCESSING_FAILED" in codes(r)


# ----------------------------------------------------------------------------- 6. duplicate / suspicious
def test_duplicate_invoice_from_ml():
    r = verify_submission(make_loan(), make_ml(duplicate_status="EXACT_DUPLICATE", duplicate_confidence=0.97))
    assert status(r) == REJECT and flag(r, "DUPLICATE_INVOICE")["severity"] == "HIGH"
    possible = verify_submission(make_loan(), make_ml(duplicate_status="POSSIBLE_DUPLICATE"))
    assert status(possible) == REVIEW
    weak = verify_submission(make_loan(), make_ml(duplicate_status="DUPLICATE", duplicate_confidence=0.6))
    assert status(weak) == REVIEW and flag(weak, "DUPLICATE_INVOICE")["severity"] == "MEDIUM"


def test_duplicate_invoice_number_found_in_history():
    same = {"submission_id": "SUB-002", "amount": 18000, "date": "2026-11-20", "invoice_number": "inv 3010", "supplier": "chennai sewing mart"}
    r = verify_submission(make_loan(prior_submissions=[same]), make_ml())
    assert status(r) == REJECT and "DUPLICATE_INVOICE_NUMBER" in codes(r)
    other_supplier = {**same, "supplier": "Totally Different Traders"}               # numbers like 001 repeat across suppliers
    assert "DUPLICATE_INVOICE_NUMBER" not in codes(verify_submission(make_loan(prior_submissions=[other_supplier]), make_ml()))
    itself = {**same, "submission_id": "SUB-003"}                                    # the record being verified is not its own duplicate
    assert "DUPLICATE_INVOICE_NUMBER" not in codes(verify_submission(make_loan(prior_submissions=[itself]), make_ml()))


def test_suspicious_or_edited_document():
    strong = verify_submission(make_loan(), make_ml(suspicious_score=0.92, suspicious_reasons=["font mismatch near total"]))
    assert status(strong) == REJECT
    assert any("font mismatch" in reason for reason in strong["decision"]["reasons"])
    assert status(verify_submission(make_loan(), make_ml(suspicious_score=0.6))) == REVIEW
    flag_only = verify_submission(make_loan(), make_ml(suspicious_score=None, is_suspicious=True))
    assert status(flag_only) == REVIEW and flag(flag_only, "SUSPICIOUS_DOCUMENT")["severity"] == "HIGH"
    unsure = verify_submission(make_loan(), make_ml(suspicious_score=0.92, ml_confidence=0.5))
    assert status(unsure) == REVIEW and unsure["decision"]["downgraded_flags"] == ["SUSPICIOUS_DOCUMENT"]


# ----------------------------------------------------------------------------- 7. unusual patterns
def test_repeated_amount_pattern():
    priors = [{"submission_id": f"SUB-00{i}", "amount": 25000, "date": f"2026-0{i + 6}-01",
               "invoice_number": f"INV-{i}", "supplier": f"Supplier {i}"} for i in (1, 2)]
    r = verify_submission(make_loan(prior_submissions=priors), make_ml())
    assert status(r) == REVIEW
    assert flag(r, "REPEATED_AMOUNT")["evidence"]["times_including_this"] == 3


def test_split_submissions_pattern():
    def prior(sid, amount, day, supplier):
        return {"submission_id": sid, "amount": amount, "date": f"2026-12-{day:02d}", "invoice_number": f"X-{sid}", "supplier": supplier}
    same_supplier = [prior("SUB-001", 8000, 5, "Chennai Sewing Mart"), prior("SUB-002", 9000, 8, "Chennai Sewing Mart")]
    r = verify_submission(make_loan(prior_submissions=same_supplier), make_ml())
    assert status(r) == REVIEW
    assert flag(r, "SPLIT_SUBMISSIONS")["evidence"] == {"count_including_this": 3, "window_days": 7, "combined_amount": 42000.0}
    diff_supplier = [prior("SUB-001", 8000, 5, "Supplier A"), prior("SUB-002", 9000, 8, "Supplier B")]
    assert "SPLIT_SUBMISSIONS" not in codes(verify_submission(make_loan(prior_submissions=diff_supplier), make_ml()))
    too_old = [prior("SUB-001", 8000, 1, "Chennai Sewing Mart"), prior("SUB-002", 9000, 2, "Chennai Sewing Mart")]
    assert "SPLIT_SUBMISSIONS" not in codes(verify_submission(make_loan(prior_submissions=too_old), make_ml()))


# ----------------------------------------------------------------------------- adapters
def test_adapter_accepts_alternative_key_names_and_formats():
    raw_loan = {
        "loanId": "LN-X", "beneficiaryId": "B9", "loan_purpose": "Dairy farming",
        "allowed_categories": "raw_materials_inventory, machinery_equipment",
        "sanctionedAmount": "₹1,00,000", "utilized_amount": "Rs. 20,000", "claimed_amount": "30000/-",
        "required_docs": "bill, photos", "documents_submitted": [{"type": "Bill"}, {"document_type": "Photograph"}],
    }
    raw_ml = {
        "doc_id": "D-9", "doc_type": "Tax Invoice", "invoice_no": "A-77",
        "supplier": {"value": "Gokul Dairy Supplies", "confidence": 0.9},
        "grand_total": {"value": 30000.0, "confidence": 0.9},
        "confidence": 93,                                                             # percent -> 0.93
        "purchase_items": [{"item": "HF cow feed 50kg", "predicted_category": "raw_materials_inventory",
                            "line_total": "30,000", "confidence": 0.9}],
    }
    loan, ml = normalize_loan(raw_loan), normalize_ml_result(raw_ml)
    assert (loan.loan_id, loan.sanctioned_amount, loan.prior_utilised_amount, loan.submitted_amount) == ("LN-X", Decimal("100000"), Decimal("20000"), Decimal("30000"))
    assert loan.approved_categories == ["raw_materials_inventory", "machinery_equipment"]
    assert loan.required_documents == ["invoice", "photo"] and loan.submitted_documents == ["invoice", "photo"]
    assert (ml.document_id, ml.document_type, ml.supplier_name, ml.invoice_total) == ("D-9", "invoice", "Gokul Dairy Supplies", Decimal("30000.0"))
    assert ml.ml_confidence == 0.93 and ml.items[0].amount == Decimal("30000") and ml.items[0].description == "HF cow feed 50kg"
    assert status(verify_submission(raw_loan, raw_ml)) == APPROVE


def test_adapter_reads_repo_native_ml_assessment_shape():
    """Shape produced today by ml/src/review_engine + extraction + classification (Member 4 / Phase 7)."""
    native_ml = {
        "document_id": "INV-001",
        "extraction_results": {
            "document_status": "PROCESSED",
            "supplier": {"name": {"value": "Sri Textiles", "confidence": 0.9}},
            "invoice": {"number": {"value": "INV-001"}, "date": {"value": "2026-12-09"}},
            "line_items": [{"description": "Industrial sewing machine", "line_total": 30000.0},
                           {"description": "Cotton fabric rolls", "line_total": 10000.0}],
            "financial_summary": {"grand_total": {"value": 40000.0}},
        },
        "classification_results": [
            {"predicted_category": "machinery_equipment", "confidence": 0.91, "ocr_confidence": 0.94, "abstained": False},
            {"predicted_category": "raw_materials_inventory", "confidence": 0.88, "ocr_confidence": 0.93, "abstained": False},
        ],
        "duplicate_signals": {"status": "NO_MATCH_FOUND"},
    }
    native_loan = {
        "loan_id": "LOAN-1", "beneficiary_ref_id": "BEN-001", "submitted_amount": 40000, "submission_id": "SUB-1",
        "approved_plan": {
            "loan_id": "LOAN-1", "approved_activity": "Tailoring unit",
            "approved_expense_lines": [
                {"line_id": "P1", "description": "Sewing machines", "category": "machinery_equipment", "approved_amount": 50000},
                {"line_id": "P2", "description": "Fabric", "category": "raw_materials_inventory", "approved_amount": 50000}],
            "overall_approved_budget": 100000, "overall_previously_verified": 10000,
        },
    }
    ml = normalize_ml_result(native_ml)
    assert [i.category for i in ml.items] == ["machinery_equipment", "raw_materials_inventory"]
    assert [i.amount for i in ml.items] == [Decimal("30000.0"), Decimal("10000.0")]
    assert ml.invoice_number == "INV-001" and ml.supplier_name == "Sri Textiles" and ml.duplicate_level == "NONE"
    assert ml.ml_confidence == 0.88                                                   # min(ocr 0.93, classifier 0.88)
    r = verify_submission(native_loan, native_ml)
    assert status(r) == APPROVE, r["decision"]["reasons"]
    assert r["utilisation"]["total_utilised_amount"] == 50000.0 and r["utilisation"]["utilisation_percentage"] == 50.0


def test_adapter_reports_which_keys_it_could_not_find():
    r = verify_submission({"loan_id": "LN-1"}, make_ml())
    warnings = " ".join(r["input_warnings"])
    assert "sanctioned_amount" in warnings and "tried:" in warnings
    assert status(r) == REVIEW


# ----------------------------------------------------------------------------- audit log
def _ticking_clock():
    start, ticks = datetime(2026, 12, 13, 13, 0, 0, tzinfo=timezone.utc), [0]

    def clock():
        ticks[0] += 1
        return start + timedelta(seconds=ticks[0])
    return clock


def test_audit_log_is_structured_timestamped_and_tamper_evident():
    r = verify_submission(make_loan(), make_ml(items=[TV_ITEM]), clock=_ticking_clock())
    log = r["audit_log"]
    assert [e["step"] for e in log] == ["INPUTS_NORMALIZED", "PURPOSE_CHECK", "UTILISATION_CHECK", "RISK_FLAGS", "ML_INTEGRATION", "DECISION_RECOMMENDED"]
    stamps = [datetime.fromisoformat(e["timestamp"]) for e in log]
    assert stamps == sorted(stamps) and all(s.tzinfo is not None for s in stamps)
    assert log[0]["prev_hash"] == GENESIS_HASH and log[-1]["outcome"] == REJECT
    assert all(e["loan_id"] == "LN-2026-0001" and e["actor"] for e in log)
    assert verify_audit_chain(log)
    assert r["verified_at"] == log[-1]["timestamp"]

    edited = copy.deepcopy(log)
    edited[2]["message"] = "Utilisation 10.00% of sanctioned amount"
    assert not verify_audit_chain(edited)
    assert not verify_audit_chain(log[:2] + log[3:])                                  # deleted entry
    assert not verify_audit_chain(list(reversed(log)))                                # re-ordered


def test_same_inputs_and_clock_give_identical_output():
    a = verify_submission(make_loan(), make_ml(), clock=_ticking_clock())
    b = verify_submission(make_loan(), make_ml(), clock=_ticking_clock())
    assert a == b


# ----------------------------------------------------------------------------- guardrails
SCENARIOS = {
    "normal approval": lambda: verify_submission(make_loan(), make_ml()),
    "purpose mismatch": lambda: verify_submission(make_loan(), make_ml(items=[TV_ITEM])),
    "over-utilisation": lambda: verify_submission(make_loan(prior_utilised_amount=90000), make_ml()),
    "missing documents": lambda: verify_submission(make_loan(submitted_documents=["invoice"]), make_ml()),
    "low ML confidence": lambda: verify_submission(make_loan(), make_ml(ml_confidence=0.55)),
    "duplicate invoice": lambda: verify_submission(make_loan(), make_ml(duplicate_status="EXACT_DUPLICATE", duplicate_confidence=0.97)),
    "edited document": lambda: verify_submission(make_loan(), make_ml(suspicious_score=0.92)),
    "repeated amount": lambda: verify_submission(make_loan(prior_submissions=[
        {"submission_id": "S1", "amount": 25000, "date": "2026-06-01"}, {"submission_id": "S2", "amount": 25000, "date": "2026-07-01"}]), make_ml()),
    "invalid amount": lambda: verify_submission(make_loan(submitted_amount="abc"), make_ml(invoice_total=None)),
    "ML missing": lambda: verify_submission(make_loan(), None),
}


def test_every_scenario_respects_loantrack_guardrails():
    for name, run in SCENARIOS.items():
        r = run()
        d = r["decision"]
        assert d["status"] in (APPROVE, REVIEW, REJECT), name
        assert d["final_decision"] == "PENDING" and d["human_review_required"] is True and d["auto_action_allowed"] is False, name
        assert d["reasons"] and d["summary"], name
        assert "fraud" not in json.dumps(r).lower(), name                            # repo rule: never accuse a beneficiary
        json.dumps(r)                                                                # whole result must be JSON-serialisable
        assert verify_audit_chain(r["audit_log"]), name


def test_inr_formatting():
    assert format_inr(125000) == "₹1,25,000.00"
    assert format_inr(999) == "₹999.00"
    assert format_inr(Decimal("12345678.5")) == "₹1,23,45,678.50"


# ----------------------------------------------------------------------------- plain runner
def _run_all():
    tests = [(n, f) for n, f in globals().items() if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:  # noqa: BLE001 - report every failure, keep going
            failed += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    if "--demo" in sys.argv:
        print("\nScenario recommendations:")
        for name, run in SCENARIOS.items():
            d = run()["decision"]
            print(f"  {name:<18} -> {d['status']:<18} {d['priority']}  {d['summary']}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(_run_all())
