"""Integration tests for Phase 14 FastAPI platform routes (demo seed, projects, annotations, review)."""

from pathlib import Path
from fastapi.testclient import TestClient

from ml.src.api.main import app

AUTH_HDR = {"X-API-Key": "loantrack-dev-key"}


def test_demo_seed_overview_and_human_review_preserves_machine_assessment(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("LOANTRACK_DB_PATH", str(tmp_path / "platform.db"))
    with TestClient(app) as client:
        r_seed = client.post("/v1/demo/seed", headers=AUTH_HDR)
        assert r_seed.status_code == 200
        created = r_seed.json()["created_assessments"]
        assert len(created) == 6

        r_ov = client.get("/v1/overview", headers=AUTH_HDR)
        assert r_ov.status_code == 200
        assert r_ov.json()["total_registered_cases"] == 1
        assert r_ov.json()["total_assessments"] == 6

        r_list = client.get("/v1/assessments?limit=3&offset=0", headers=AUTH_HDR)
        assert r_list.status_code == 200
        assert r_list.json()["total"] == 6
        assert len(r_list.json()["items"]) == 3

        aid = created[0]
        r_before = client.get(f"/v1/assessments/{aid}", headers=AUTH_HDR).json()
        orig_status = r_before["review_status"]
        orig_priority = r_before["priority"]

        r_rev = client.post(
            f"/v1/assessments/{aid}/review",
            headers=AUTH_HDR,
            json={"reviewer_id": "OFF-101", "decision": "VERIFIED", "reason": "Invoice matches approved tailoring plan."},
        )
        assert r_rev.status_code == 200
        after = r_rev.json()
        assert after["final_decision"] == "VERIFIED"
        assert after["review_status"] == orig_status
        assert after["priority"] == orig_priority
        assert len(after["human_reviewer_history"]) == 1


def test_annotation_workflow_override_second_review_and_adjudication(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("LOANTRACK_DB_PATH", str(tmp_path / "ann.db"))
    with TestClient(app) as client:
        # Override without reason must fail 422
        r_bad = client.post(
            "/v1/annotations",
            headers=AUTH_HDR,
            json={
                "assessment_id": "ASSESS-1",
                "document_id": "DOC-1",
                "purchase_description": "LED Television 43 inch",
                "predicted_category": "other_approved_expenses",
                "human_category": "unknown_unclear",
                "human_cls_status": "OVERRIDDEN",
                "predicted_matching_status": "NOT_MATCHED_TO_PROVIDED_PLAN",
                "human_matching_status": "NOT_MATCHED_TO_PROVIDED_PLAN",
                "reviewer_id": "REV-1",
            },
        )
        assert r_bad.status_code == 422

        # Valid annotation + second review disagreement + adjudication
        r_ok = client.post(
            "/v1/annotations",
            headers=AUTH_HDR,
            json={
                "assessment_id": "ASSESS-1",
                "document_id": "DOC-1",
                "purchase_description": "LED Television 43 inch",
                "predicted_category": "other_approved_expenses",
                "human_category": "unknown_unclear",
                "human_cls_status": "OVERRIDDEN",
                "predicted_matching_status": "NOT_MATCHED_TO_PROVIDED_PLAN",
                "human_matching_status": "NOT_MATCHED_TO_PROVIDED_PLAN",
                "override_reason": "Entertainment appliance not in tailoring taxonomy.",
                "reviewer_id": "REV-1",
                "is_synthetic_demo": True,
            },
        )
        assert r_ok.status_code == 200
        ann_id = r_ok.json()["annotation_id"]

        r_sec = client.post(
            f"/v1/annotations/{ann_id}/second-review",
            headers=AUTH_HDR,
            json={
                "second_reviewer_id": "REV-2",
                "second_human_category": "furniture_fixtures",
                "second_human_matching_status": "NOT_MATCHED_TO_PROVIDED_PLAN",
            },
        )
        assert r_sec.status_code == 200
        assert r_sec.json()["disagreement_flag"] is True

        r_adj = client.post(
            f"/v1/annotations/{ann_id}/adjudicate",
            headers=AUTH_HDR,
            json={
                "adjudicator_id": "ADJ-1",
                "adjudicated_category": "unknown_unclear",
                "adjudicated_matching_status": "NOT_MATCHED_TO_PROVIDED_PLAN",
                "adjudication_notes": "Confirmed unapproved consumer electronics.",
            },
        )
        assert r_adj.status_code == 200
        assert r_adj.json()["adjudication_status"] == "ADJUDICATED"

        r_csv = client.get("/v1/annotations/export?fmt=csv", headers=AUTH_HDR)
        assert r_csv.status_code == 200
        assert "LED Television 43 inch" in r_csv.text
