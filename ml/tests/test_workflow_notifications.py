"""Integration & security tests for Persistent Notifications, Document Workflow Timeline, IDOR protection, and Sanitization."""

import json
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from ml.src.api import main

app = main.app

API_KEY = "loantrack-dev-key"

@pytest.fixture(autouse=True)
def mock_heavy_ml_startup(monkeypatch):
    """Avoid loading compiled ML models during API workflow tests."""

    class FakeClassifier:
        embedder = None
        meta = {"selected_model": "test-classifier"}

    class FakeClassificationService:
        def __init__(self):
            self.classifier = FakeClassifier()
            self.model_version = "test-classifier"

        def classify_items(self, line_items, default_ocr_conf=None):
            return [
                {
                    "predicted_category": "machinery_equipment",
                    "alternatives": [],
                    "confidence": 0.95,
                    "ocr_confidence": item.get("ocr_confidence", default_ocr_conf),
                    "abstained": False,
                    "review_required": False,
                    "explanation": "Deterministic test classification.",
                }
                for item in line_items
            ]

    class FakeMatchingService:
        def __init__(self):
            self.model_version = "test-matcher"

        def match_items(
            self,
            plan_dict,
            document_id,
            line_items,
            classifications,
            duplicate_status="NO_MATCH_FOUND",
            default_ocr_conf=None,
        ):
            results = []
            approved_lines = plan_dict.get("approved_expense_lines") or []

            for index, item in enumerate(line_items):
                approved_line = approved_lines[0] if approved_lines else {}
                results.append({
                    "status": "ALIGNED",
                    "matched_expense_line": approved_line.get("line_id"),
                    "purchase_description": item.get("description", ""),
                    "matching_signals": ["Deterministic test match."],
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




def _hdr(role: str = "", actor_id: str = "", ben_id: str = "") -> dict:
    h = {"X-API-Key": API_KEY}
    if role:
        h["X-Actor-Role"] = role
    if actor_id:
        h["X-Actor-Id"] = actor_id
    if ben_id:
        h["X-Beneficiary-Ref-Id"] = ben_id
    return h


def _seed_two_beneficiaries(client: TestClient) -> dict:
    # Seed DEMO-BEN-001 via /v1/demo/seed
    r_seed = client.post("/v1/demo/seed", headers=_hdr("OFFICIAL", "OFF-101"))
    assert r_seed.status_code == 200
    demo_aids = r_seed.json()["created_assessments"]

    # Create a second real beneficiary project & assessment (BEN-OTHER-002)
    other_plan = {
        "loan_id": "LOAN-OTHER-002",
        "approved_activity": "Dairy farm",
        "overall_approved_budget": 60000.0,
        "approved_expense_lines": [
            {"line_id": "P-1", "description": "Milking machine", "category": "machinery_equipment", "approved_amount": 60000.0, "restrictions": []}
        ],
    }
    app.state.services["store"].upsert_project({
        "loan_id": "LOAN-OTHER-002",
        "beneficiary_ref_id": "BEN-OTHER-002",
        "approved_activity": "Dairy farm",
        "sanctioned_amount": 60000.0,
        "disbursed_amount": 60000.0,
        "approved_plan": other_plan,
        "is_demo": False,
        "created_at": "2026-12-01T00:00:00+00:00",
    })
    r_other = client.post(
        "/v1/assessments",
        headers=_hdr("OFFICIAL", "OFF-101"),
        json={
            "loan_id": "LOAN-OTHER-002",
            "beneficiary_ref_id": "BEN-OTHER-002",
            "document_id": "DOC-OTHER-002",
            "approved_plan": other_plan,
            "extracted_invoice": {
                "document_status": "PROCESSED",
                "supplier": {"name": {"value": "Dairy Supply Co"}},
                "invoice": {"number": {"value": "INV-902"}, "date": {"value": "2026-12-02"}},
                "financial_summary": {"grand_total": {"value": 45000}},
                "validation": {"arithmetic_status": "CONSISTENT", "warnings": []},
            },
            "line_items": [{"description": "Milking machine unit", "quantity": 1, "unit_price": 45000, "line_total": 45000}],
            "ocr_text": "Dairy Supply Co INV-902 Milking machine unit 45000",
            "ocr_confidence": 0.93,
        },
    )
    assert r_other.status_code == 200
    return {"demo_aids": demo_aids, "other_aid": r_other.json()["assessment_id"]}


def test_notification_lifecycle_and_restart_persistence(monkeypatch, tmp_path: Path):
    db_file = str(tmp_path / "notif_persist.db")
    monkeypatch.setenv("LOANTRACK_DB_PATH", db_file)

    with TestClient(app) as c1:
        ids = _seed_two_beneficiaries(c1)
        demo_aid = ids["demo_aids"][0]

        # Official has unread notifications from demo seed + second assessment
        r_off_cnt = c1.get("/v1/notifications/unread-count", headers=_hdr("OFFICIAL", "OFF-101"))
        assert r_off_cnt.status_code == 200
        assert r_off_cnt.json()["unread_count"] >= 7

        # Official records ADDITIONAL_INFORMATION_REQUESTED -> notifies DEMO-BEN-001
        r_rev = c1.post(
            f"/v1/assessments/{demo_aid}/review",
            headers=_hdr("OFFICIAL", "OFF-101"),
            json={"reviewer_id": "OFF-101", "decision": "ADDITIONAL_INFORMATION_REQUESTED", "reason": "Need GST stamp visible."},
        )
        assert r_rev.status_code == 200

        # Beneficiary checks unread count & lists notifications
        ben_hdr = _hdr("BENEFICIARY", "DEMO-BEN-001", "DEMO-BEN-001")
        r_ben_list = c1.get("/v1/notifications", headers=ben_hdr)
        assert r_ben_list.status_code == 200
        ben_data = r_ben_list.json()
        assert ben_data["unread_count"] >= 2
        target_ntf_id = ben_data["items"][0]["notification_id"]

        # Mark one notification as read
        r_read = c1.patch(f"/v1/notifications/{target_ntf_id}/read", headers=ben_hdr, json={"is_read": True})
        assert r_read.status_code == 200
        assert r_read.json()["is_read"] is True
        assert r_read.json()["read_by"] == "DEMO-BEN-001"

        # Mark all remaining official notifications as read
        r_read_all = c1.post("/v1/notifications/read-all", headers=_hdr("OFFICIAL", "OFF-101"))
        assert r_read_all.status_code == 200
        assert r_read_all.json()["updated_count"] >= 7

    # Simulate server restart and confirm read/unread state persisted
    with TestClient(app) as c2:
        assert c2.get("/v1/notifications/unread-count", headers=_hdr("OFFICIAL", "OFF-101")).json()["unread_count"] == 0
        ben_after = c2.get("/v1/notifications", headers=_hdr("BENEFICIARY", "DEMO-BEN-001", "DEMO-BEN-001")).json()
        matched = [n for n in ben_after["items"] if n["notification_id"] == target_ntf_id]
        assert len(matched) == 1
        assert matched[0]["is_read"] is True


def test_document_timeline_upload_review_resubmission_and_ocr_failure(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("LOANTRACK_DB_PATH", str(tmp_path / "timeline.db"))
    img_bytes = Path("ml/data/test_invoice.png").read_bytes()

    with TestClient(app) as client:
        client.post("/v1/demo/seed", headers=_hdr("OFFICIAL", "OFF-101"))

        # 1. Beneficiary uploads real invoice (mock OCR quickly so test stays fast & deterministic)
        monkeypatch.setattr(
            app.state.services["extraction"],
            "extract_from_file",
            lambda _path, doc_id: {
                "extracted": {
                    "document_id": doc_id,
                    "document_status": "PROCESSED",
                    "supplier": {"name": {"value": "Apex Sewing"}},
                    "invoice": {"number": {"value": "INV-T1"}, "date": {"value": "2026-12-10"}},
                    "line_items": [{"description": "Industrial sewing machine", "quantity": 1, "unit_price": 40000, "line_total": 40000}],
                    "financial_summary": {"grand_total": {"value": 40000}},
                    "validation": {"arithmetic_status": "CONSISTENT", "warnings": []},
                },
                "ocr_text": "Apex Sewing INV-T1 Industrial sewing machine 40000",
                "ocr_confidence": 0.94,
            },
        )
        ben_hdr = _hdr("BENEFICIARY", "DEMO-BEN-001", "DEMO-BEN-001")
        r_up = client.post(
            "/v1/documents/analyze",
            headers=ben_hdr,
            files={"file": ("inv.png", img_bytes, "image/png")},
            data={"loan_id": "DEMO-LOAN-001", "approved_plan_json": "{}", "document_id": "DOC-TL-01"},
        )
        assert r_up.status_code == 200
        up_json = r_up.json()
        # Internal ML fields must never be returned to beneficiary
        assert "priority" not in up_json
        assert "duplicate_signals" not in up_json
        assert "signals" not in up_json
        assert "reasons" not in up_json
        aid = up_json["assessment_id"]

        # 2. Official reviews -> Beneficiary responds -> check timeline
        assert client.post(
            f"/v1/assessments/{aid}/review",
            headers=_hdr("OFFICIAL", "OFF-101"),
            json={"reviewer_id": "OFF-101", "decision": "ADDITIONAL_INFORMATION_REQUESTED", "reason": "Attach delivery note."},
        ).status_code == 200

        r_resp = client.post(
            "/v1/submissions/respond",
            headers=ben_hdr,
            data={
                "loan_id": "DEMO-LOAN-001",
                "beneficiary_ref_id": "DEMO-BEN-001",
                "parent_submission_id": "DOC-TL-01",
                "submission_type": "EXPLANATION",
                "notes": "Uploaded stamped delivery receipt.",
            },
        )
        assert r_resp.status_code == 200

        # Official sees all stages including internal ML_SIGNALS_RECORDED
        r_off_tl = client.get("/v1/documents/DOC-TL-01/timeline", headers=_hdr("OFFICIAL", "OFF-101"))
        assert r_off_tl.status_code == 200
        off_types = [e["event_type"] for e in r_off_tl.json()["events"]]
        assert off_types == [
            "UPLOAD_VALIDATED",
            "OCR_COMPLETED",
            "ASSESSMENT_CREATED",
            "ML_SIGNALS_RECORDED",
            "HUMAN_DECISION_RECORDED",
            "BENEFICIARY_RESPONSE_SUBMITTED",
        ]

        # Beneficiary timeline hides internal ML_SIGNALS_RECORDED
        r_ben_tl = client.get("/v1/documents/DOC-TL-01/timeline", headers=ben_hdr)
        assert r_ben_tl.status_code == 200
        ben_types = [e["event_type"] for e in r_ben_tl.json()["events"]]
        assert "ML_SIGNALS_RECORDED" not in ben_types
        assert "BENEFICIARY_RESPONSE_SUBMITTED" in ben_types

        # 3. Simulated OCR failure records OCR_FAILED event + notifications
        def boom(*_args, **_kwargs):
            raise RuntimeError("OCR crash")

        monkeypatch.setattr(app.state.services["extraction"], "extract_from_file", boom)
        r_fail = client.post(
            "/v1/documents/analyze",
            headers=ben_hdr,
            files={"file": ("bad_scan.png", img_bytes, "image/png")},
            data={"loan_id": "DEMO-LOAN-001", "approved_plan_json": "{}", "document_id": "DOC-TL-FAIL"},
        )
        assert r_fail.status_code == 500

        r_fail_tl = client.get("/v1/documents/DOC-TL-FAIL/timeline", headers=ben_hdr)
        assert r_fail_tl.status_code == 200
        fail_types = [e["event_type"] for e in r_fail_tl.json()["events"]]
        assert "OCR_FAILED" in fail_types


def test_idor_protection_and_beneficiary_list_sanitization(monkeypatch, tmp_path: Path):
    db_path = tmp_path / "security.db"
    monkeypatch.setenv("LOANTRACK_DB_PATH", str(db_path))

    with TestClient(app) as client:
        ids = _seed_two_beneficiaries(client)
        ben_hdr = _hdr("BENEFICIARY", "DEMO-BEN-001", "DEMO-BEN-001")
        other_hdr = _hdr("BENEFICIARY", "BEN-OTHER-002", "BEN-OTHER-002")

        # Cross-beneficiary IDOR attempts must all return 403
        assert client.get(f"/v1/assessments/{ids['other_aid']}", headers=ben_hdr).status_code == 403
        assert client.get("/v1/projects/LOAN-OTHER-002", headers=ben_hdr).status_code == 403
        assert client.get("/v1/documents/DOC-OTHER-002/timeline", headers=ben_hdr).status_code == 403
        assert client.get("/v1/documents/DEMO-DOC-01/file", headers=other_hdr).status_code == 403
        assert client.get("/v1/overview", headers=ben_hdr).status_code == 403
        assert client.post("/v1/demo/reset", headers=ben_hdr).status_code == 403

        # Notification IDOR check
        other_ntfs = client.get("/v1/notifications", headers=other_hdr).json()["items"]
        assert len(other_ntfs) >= 1
        other_ntf_id = other_ntfs[0]["notification_id"]
        assert client.patch(f"/v1/notifications/{other_ntf_id}/read", headers=ben_hdr, json={"is_read": True}).status_code == 403

        # List sanitization & strict scoping on GET /v1/assessments and GET /v1/projects/{id}
        r_list = client.get("/v1/assessments?beneficiary_ref_id=BEN-OTHER-002", headers=ben_hdr)
        assert r_list.status_code == 200
        items = r_list.json()["items"]
        assert len(items) == 6
        assert all(it["beneficiary_ref_id"] == "DEMO-BEN-001" for it in items)
        for it in items:
            assert "priority" not in it
            assert "duplicate_signals" not in it
            assert "signals" not in it
            assert "reasons" not in it

        r_proj = client.get("/v1/projects/DEMO-LOAN-001", headers=ben_hdr)
        assert r_proj.status_code == 200
        for a in r_proj.json()["assessments"]:
            assert "priority" not in a
            assert "duplicate_signals" not in a

        # Beneficiary can download own document file with nosniff header
        r_file = client.get("/v1/documents/DEMO-DOC-01/file", headers=ben_hdr)
        assert r_file.status_code == 200
        assert r_file.headers.get("x-content-type-options") == "nosniff"

        # Demo reset removes DEMO-% notifications/events while preserving BEN-OTHER-002
        r_reset = client.post("/v1/demo/reset", headers=_hdr("OFFICIAL", "OFF-101"))
        assert r_reset.status_code == 200
        assert r_reset.json()["deleted"]["events_deleted"] > 0
        assert r_reset.json()["deleted"]["notifications_deleted"] > 0
        assert client.get(f"/v1/assessments/{ids['other_aid']}", headers=other_hdr).status_code == 200

        # Verify SQLiteStore._connect() enforces foreign keys (rejects orphan human_reviews row)
        store = app.state.services["store"]
        with store._connect() as conn:
            assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
            try:
                conn.execute(
                    "INSERT INTO human_reviews (assessment_id, reviewer_id, decision, reason, reviewed_at) VALUES (?, ?, ?, ?, ?)",
                    ("NONEXISTENT-ASSESS", "OFF-101", "VERIFIED", "test", "2026-12-13T00:00:00Z"),
                )
                assert False, "Expected sqlite3.IntegrityError due to foreign key constraint"
            except sqlite3.IntegrityError:
                pass
