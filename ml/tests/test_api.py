"""End-to-end FastAPI, persistence, auth, and ML integration tests for LoanTrack Phase 9."""

import json
import time
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from ml.src.api import main

app = main.app


@pytest.fixture(autouse=True)
def mock_heavy_ml_startup(monkeypatch):
    """Keep API tests independent of blocked compiled ML model DLLs."""

    class FakeClassifier:
        embedder = None
        meta = {"selected_model": "test-classifier"}

    class FakeClassificationService:
        def __init__(self):
            self.classifier = FakeClassifier()
            self.model_version = "test-classifier"

        def classify_items(self, line_items, default_ocr_conf=None):
            results = []
            for item in line_items:
                description = str(item.get("description", "")).lower()
                category = (
                    "consumer_electronics"
                    if any(word in description for word in ("television", "electronics", "led tv"))
                    else "machinery_equipment"
                )
                results.append({
                    "predicted_category": category,
                    "alternatives": [],
                    "confidence": 0.95,
                    "ocr_confidence": item.get("ocr_confidence", default_ocr_conf),
                    "abstained": False,
                    "review_required": False,
                    "explanation": "Deterministic description-based test classification.",
                })
            return results

    class FakeMatchingService:
        def __init__(self):
            self.model_version = "test-matcher"

        def match_items(
            self, plan_dict, document_id, line_items, classifications,
            duplicate_status="NO_MATCH_FOUND", default_ocr_conf=None,
        ):
            approved_lines = plan_dict.get("approved_expense_lines") or []
            approved_categories = {
                line.get("category")
                for line in approved_lines
                if line.get("category")
            }
            results = []

            for index, item in enumerate(line_items):
                classification = classifications[index] if index < len(classifications) else {}
                category = classification.get("predicted_category")
                is_aligned = category in approved_categories
                approved_line = next(
                    (
                        line for line in approved_lines
                        if line.get("category") == category
                    ),
                    {},
                )

                results.append({
                    "status": (
                        "ALIGNED"
                        if is_aligned
                        else "NOT_MATCHED_TO_PROVIDED_PLAN"
                    ),
                    "matched_expense_line": approved_line.get("line_id") if is_aligned else None,
                    "purchase_description": item.get("description", ""),
                    "matching_signals": (
                        ["Deterministic test match."]
                        if is_aligned
                        else ["Purchase category is not included in the approved plan."]
                    ),
                    "confidence_score": 0.95,
                    "budget_validation": {
                        "status": "WITHIN_LINE_BUDGET",
                        "warnings": [],
                    },
                    "human_review_required": False,
                    "source_evidence": {
                        "document_id": document_id,
                        "line_item_id": f"ITEM-{index + 1:03d}",
                    },
                })

            return results

    monkeypatch.setattr(main, "ClassificationService", FakeClassificationService)
    monkeypatch.setattr(main, "MatchingService", FakeMatchingService)


AUTH_HDR = {"X-API-Key": "loantrack-dev-key"}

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


def test_health_and_models_status(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("LOANTRACK_DB_PATH", str(tmp_path / "h.db"))
    with TestClient(app) as client:
        r1 = client.get("/health")
        assert r1.status_code == 200
        assert r1.json()["status"] == "ok"
        r2 = client.get("/v1/models/status")
        assert r2.status_code == 200
        assert r2.json()["review_engine"]["ready"] is True


def test_auth_required_on_all_sensitive_endpoints(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("LOANTRACK_DB_PATH", str(tmp_path / "auth.db"))
    with TestClient(app) as client:
        assert client.post("/v1/assessments", json={}).status_code == 401
        assert client.get("/v1/assessments/ASSESS-123").status_code == 401
        assert client.post("/v1/assessments/ASSESS-123/review", json={"reviewer_id": "O1", "decision": "VERIFIED", "reason": "ok"}).status_code == 401
        assert client.post(
            "/v1/documents/analyze",
            files={"file": ("a.jpg", b"123", "image/jpeg")},
            data={"loan_id": "L1", "approved_plan_json": "{}"},
        ).status_code == 401


def test_assessments_and_persistence_across_restart(monkeypatch, tmp_path: Path):
    db_file = str(tmp_path / "persist.db")
    monkeypatch.setenv("LOANTRACK_DB_PATH", db_file)

    payload_ok = {
        "loan_id": "DEMO-001",
        "beneficiary_ref_id": "BEN-101",
        "document_id": "DOC-ALIGN-1",
        "approved_plan": TAILORING_PLAN,
        "extracted_invoice": {
            "document_status": "PROCESSED",
            "supplier": {"name": {"value": "Demo Sewing"}, "gstin": {"value": "29ABCDE1234F1Z5"}},
            "invoice": {"number": {"value": "INV-101"}, "date": {"value": "2026-01-10"}},
            "financial_summary": {"grand_total": {"value": 40000}},
            "validation": {"arithmetic_status": "CONSISTENT", "warnings": []},
        },
        "line_items": [{"description": "Industrial sewing machine 550W", "quantity": 1, "unit_price": 40000, "line_total": 40000}],
        "ocr_text": "Demo Sewing 29ABCDE1234F1Z5 INV-101 10/01/2026 Industrial sewing machine 550W 40000",
        "ocr_confidence": 0.94,
    }

    with TestClient(app) as client1:
        r_ok = client1.post("/v1/assessments", headers=AUTH_HDR, json=payload_ok)
        assert r_ok.status_code == 200
        d_ok = r_ok.json()
        assert d_ok["review_status"] == "NO_IMMEDIATE_REVIEW_FLAG"
        assert d_ok["final_decision"] == "PENDING"
        aid = d_ok["assessment_id"]

        r_rev = client1.post(
            f"/v1/assessments/{aid}/review",
            headers=AUTH_HDR,
            json={"reviewer_id": "OFF-01", "decision": "VERIFIED", "reason": "Verified original receipt"},
        )
        assert r_rev.status_code == 200
        assert r_rev.json()["final_decision"] == "VERIFIED"

        # Unmatched purchase
        r_unm = client1.post("/v1/assessments", headers=AUTH_HDR, json={
            "loan_id": "DEMO-001",
            "document_id": "DOC-UNM-1",
            "approved_plan": TAILORING_PLAN,
            "extracted_invoice": {
                "document_status": "PROCESSED",
                "invoice": {"number": {"value": "INV-102"}, "date": {"value": "2026-01-12"}},
                "financial_summary": {"grand_total": {"value": 30000}},
                "validation": {"arithmetic_status": "CONSISTENT", "warnings": []},
            },
            "line_items": [{"description": "LED Smart Television 43 inch", "line_total": 30000}],
            "ocr_text": "Electronics World INV-102 12/01/2026 LED Smart Television 43 inch 30000",
            "ocr_confidence": 0.95,
        })
        assert r_unm.status_code == 200
        assert r_unm.json()["review_status"] == "PURPOSE_MISMATCH_REVIEW"

    # Simulate full server restart with a new TestClient(app) pointing at the same SQLite DB
    with TestClient(app) as client2:
        r_get = client2.get(f"/v1/assessments/{aid}", headers=AUTH_HDR)
        assert r_get.status_code == 200
        persisted = r_get.json()
        assert persisted["final_decision"] == "VERIFIED"
        assert len(persisted["human_reviewer_history"]) == 1
        assert persisted["review_status"] == "NO_IMMEDIATE_REVIEW_FLAG"  # Machine assessment preserved!

        # Re-submitting same invoice after restart must still trigger duplicate detection
        dup_payload = dict(payload_ok, document_id="DOC-DUP-AFTER-RESTART")
        r_dup = client2.post("/v1/assessments", headers=AUTH_HDR, json=dup_payload)
        assert r_dup.status_code == 200
        assert r_dup.json()["review_status"] == "POSSIBLE_DUPLICATE_REVIEW"
        assert r_dup.json()["priority"] == "PRIORITY_1"


def test_corrupt_and_unsupported_document_upload(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("LOANTRACK_DB_PATH", str(tmp_path / "bad.db"))
    with TestClient(app) as client:
        r_bad_ext = client.post(
            "/v1/documents/analyze",
            headers=AUTH_HDR,
            files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
            data={"loan_id": "DEMO-001", "approved_plan_json": json.dumps(TAILORING_PLAN)},
        )
        assert r_bad_ext.status_code == 400

        r_corrupt = client.post(
            "/v1/documents/analyze",
            headers=AUTH_HDR,
            files={"file": ("broken.jpg", b"not-a-jpeg", "image/jpeg")},
            data={"loan_id": "DEMO-001", "approved_plan_json": json.dumps(TAILORING_PLAN)},
        )
        assert r_corrupt.status_code == 400


def test_end_to_end_image_analyze_with_mocked_extraction(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("LOANTRACK_DB_PATH", str(tmp_path / "e2e.db"))

    class FakeExtractionService:
        ready = True
        model_version = "test-only mocked extraction"

        def extract_from_file(self, tmp_path, document_id):
            extracted = {
                "document_id": document_id,
                "document_status": "PROCESSED",
                "page_count": 1,
                "supplier": {
                    "name": {"value": "Demo Sewing", "confidence": 0.95},
                    "gstin": {"value": "29ABCDE1234F1Z5", "confidence": 0.95},
                },
                "invoice": {
                    "number": {"value": "INV-TEST-001", "confidence": 0.95},
                    "date": {"value": "2026-01-10", "confidence": 0.95},
                    "currency": "INR",
                },
                "line_items": [{
                    "description": "Industrial sewing machine 550W",
                    "quantity": 1,
                    "unit_price": 40000,
                    "line_total": 40000,
                    "ocr_confidence": 0.95,
                }],
                "financial_summary": {
                    "subtotal": {"value": 40000},
                    "tax": {"value": 0},
                    "grand_total": {"value": 40000},
                },
                "validation": {
                    "arithmetic_status": "CONSISTENT",
                    "budget_status": "NOT_CHECKED",
                    "warnings": [],
                },
            }
            return {
                "extracted": extracted,
                "ocr_text": "Demo Sewing INV-TEST-001 Industrial sewing machine 550W 40000",
                "ocr_confidence": 0.95,
            }

    # Test the upload/API workflow without claiming that PaddleOCR ran.
    monkeypatch.setattr(main, "ExtractionService", FakeExtractionService)

    img_path = Path("ml/data/test_invoice.png")
    assert img_path.exists()
    with TestClient(app) as client:
        t0 = time.perf_counter()
        with open(img_path, "rb") as f:
            r = client.post(
                "/v1/documents/analyze",
                headers=AUTH_HDR,
                files={"file": ("test_invoice.png", f.read(), "image/png")},
                data={
                    "loan_id": "DEMO-001",
                    "beneficiary_ref_id": "BEN-E2E",
                    "document_id": "DOC-E2E-IMG",
                    "approved_plan_json": json.dumps(TAILORING_PLAN),
                },
            )
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        print("\nSTATUS:", r.status_code)
        print("RESPONSE BODY:", r.text)
        assert r.status_code == 200
        body = r.json()
        assert body["document_id"] == "DOC-E2E-IMG"
        assert body["extraction_results"]["document_status"] == "PROCESSED"
        assert body["final_decision"] == "PENDING"
        print(f"E2E /v1/documents/analyze latency_ms={dt_ms} status={body['review_status']}")
