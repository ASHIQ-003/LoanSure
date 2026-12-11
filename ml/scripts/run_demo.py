"""Deterministic End-to-End LoanTrack Demo (Upload -> ML Assessment -> Duplicate -> Human Review)."""

import json
import os
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from ml.src.api.main import app

AUTH_HDR = {"X-API-Key": "loantrack-dev-key"}


def main():
    tmp_db = Path(tempfile.gettempdir()) / "loantrack_demo.db"
    tmp_db.unlink(missing_ok=True)
    os.environ["LOANTRACK_DB_PATH"] = str(tmp_db)

    tailoring_plan = {
        "loan_id": "LOAN-TAILOR-2026-001",
        "approved_activity": "Tailoring business",
        "approved_expense_lines": [
            {"line_id": "PLAN-001", "description": "Industrial sewing machines", "category": "machinery_equipment", "approved_amount": 50000, "restrictions": ["no domestic consumer electronics"]},
            {"line_id": "PLAN-002", "description": "Fabric and raw materials", "category": "raw_materials_inventory", "approved_amount": 30000, "restrictions": []},
        ],
    }

    img_bytes = Path("ml/data/test_invoice.png").read_bytes()

    with TestClient(app) as client:
        # 1. Upload invoice image
        r1 = client.post(
            "/v1/documents/analyze",
            headers=AUTH_HDR,
            files={"file": ("sewing_invoice.png", img_bytes, "image/png")},
            data={
                "loan_id": tailoring_plan["loan_id"],
                "beneficiary_ref_id": "BEN-DEMO-01",
                "document_id": "INV-DEMO-001",
                "approved_plan_json": json.dumps(tailoring_plan),
            },
        )
        a1 = r1.json()

        # 2. Re-upload exact same image under a different filename
        r2 = client.post(
            "/v1/documents/analyze",
            headers=AUTH_HDR,
            files={"file": ("reupload_different_name.png", img_bytes, "image/png")},
            data={
                "loan_id": tailoring_plan["loan_id"],
                "beneficiary_ref_id": "BEN-DEMO-01",
                "document_id": "INV-DEMO-002",
                "approved_plan_json": json.dumps(tailoring_plan),
            },
        )
        a2 = r2.json()

        # 3. Authorised human official reviews first assessment
        r3 = client.post(
            f"/v1/assessments/{a1['assessment_id']}/review",
            headers=AUTH_HDR,
            json={"reviewer_id": "OFFICIAL-DIST-04", "decision": "VERIFIED", "reason": "Verified original invoice and machine serial number."},
        )
        a1_reviewed = r3.json()

    demo_out = {
        "step_1_initial_upload": {
            "assessment_id": a1["assessment_id"],
            "review_status": a1["review_status"],
            "priority": a1["priority"],
            "signals": a1["signals"],
            "reasons": a1["reasons"],
            "final_decision": a1["final_decision"],
        },
        "step_2_renamed_reupload": {
            "assessment_id": a2["assessment_id"],
            "review_status": a2["review_status"],
            "priority": a2["priority"],
            "duplicate_signals": a2["duplicate_signals"],
            "reasons": a2["reasons"],
        },
        "step_3_human_review": {
            "assessment_id": a1_reviewed["assessment_id"],
            "final_decision": a1_reviewed["final_decision"],
            "human_reviewer_history": a1_reviewed["human_reviewer_history"],
        },
    }
    Path("ml/reports/phase9").mkdir(parents=True, exist_ok=True)
    with open("ml/reports/phase9/demo_output.json", "w", encoding="utf-8") as f:
        json.dump(demo_out, f, indent=2)
    try:
        tmp_db.unlink(missing_ok=True)
    except PermissionError:
        pass
    print(json.dumps(demo_out, indent=2))


if __name__ == "__main__":
    main()
