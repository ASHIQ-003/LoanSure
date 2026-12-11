"""Phase 15 reliability, recovery, demo-reset isolation, and ML failure-handling tests."""

import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from ml.src.api.main import app

AUTH_HDR = {"X-API-Key": "loantrack-dev-key"}


def test_demo_reset_preserves_non_demo_records_and_backup_restore(monkeypatch, tmp_path: Path):
    db_file = tmp_path / "rc.db"
    backup_file = tmp_path / "rc_backup.db"
    monkeypatch.setenv("LOANTRACK_DB_PATH", str(db_file))

    with TestClient(app) as client:
        # 1. Create a non-demo assessment
        r_real = client.post(
            "/v1/assessments",
            headers=AUTH_HDR,
            json={
                "loan_id": "LOAN-REAL-999",
                "beneficiary_ref_id": "BEN-REAL-999",
                "document_id": "DOC-REAL-999",
                "approved_plan": {
                    "loan_id": "LOAN-REAL-999",
                    "approved_activity": "Dairy",
                    "approved_expense_lines": [],
                    "overall_approved_budget": 50000.0,
                },
                "extracted_invoice": {"supplier": {"name": {"value": "Real Vendor"}}, "invoice": {"number": {"value": "R-1"}}, "financial_summary": {"grand_total": {"value": 10000.0}}},
                "line_items": [{"description": "Milking machine", "quantity": 1, "unit_price": 10000.0, "line_total": 10000.0}],
                "ocr_confidence": 0.92,
            },
        )
        assert r_real.status_code == 200
        real_aid = r_real.json()["assessment_id"]

        # 2. Seed and then reset demo data -> non-demo must survive!
        assert client.post("/v1/demo/seed", headers=AUTH_HDR).status_code == 200
        r_reset = client.post("/v1/demo/reset", headers=AUTH_HDR)
        assert r_reset.status_code == 200
        assert client.get(f"/v1/assessments/{real_aid}", headers=AUTH_HDR).status_code == 200

        # 3. Atomic SQLite backup & restore verification
        src = sqlite3.connect(str(db_file))
        dst = sqlite3.connect(str(backup_file))
        src.backup(dst)
        dst.close()
        src.close()

        conn_check = sqlite3.connect(str(backup_file))
        count = conn_check.execute("SELECT COUNT(*) FROM assessments WHERE assessment_id = ?", (real_aid,)).fetchone()[0]
        conn_check.close()
        assert count == 1


def test_corrupt_pdf_and_ocr_failure_never_silently_succeed(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("LOANTRACK_DB_PATH", str(tmp_path / "fail.db"))
    with TestClient(app) as client:
        # Corrupt PDF -> 400
        r_pdf = client.post(
            "/v1/documents/analyze",
            headers=AUTH_HDR,
            files={"file": ("corrupt.pdf", b"not-a-pdf-header", "application/pdf")},
            data={"loan_id": "LOAN-FAIL", "approved_plan_json": '{"loan_id":"LOAN-FAIL","approved_activity":"Tailoring","approved_expense_lines":[]}'},
        )
        assert r_pdf.status_code == 400

        # OCR subprocess failure -> 500 (never silent success)
        def boom(*_args, **_kwargs):
            raise RuntimeError("Simulated PaddleOCR subprocess crash")

        monkeypatch.setattr(app.state.services["extraction"], "extract_from_file", boom)
        r_ocr_err = client.post(
            "/v1/documents/analyze",
            headers=AUTH_HDR,
            files={"file": ("valid.png", Path("ml/data/test_invoice.png").read_bytes(), "image/png")},
            data={"loan_id": "LOAN-FAIL", "approved_plan_json": '{"loan_id":"LOAN-FAIL","approved_activity":"Tailoring","approved_expense_lines":[]}'},
        )
        assert r_ocr_err.status_code == 500
        assert "OCR/Extraction failed" in r_ocr_err.json()["detail"]
