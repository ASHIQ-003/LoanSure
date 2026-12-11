"""Phase 15 performance & concurrency benchmark (cold start, warm start, 1/2 OCR, 10 assessments, DB)."""

import json
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient

from ml.src.api.main import app

AUTH_HDR = {"X-API-Key": "loantrack-dev-key"}
PLAN = {
    "loan_id": "PERF-001",
    "approved_activity": "Tailoring business",
    "overall_approved_budget": 100000.0,
    "approved_expense_lines": [
        {"line_id": "P1", "description": "Sewing machines", "category": "machinery_equipment", "approved_amount": 50000.0}
    ],
}


def main():
    with tempfile.TemporaryDirectory() as td:
        import os
        os.environ["LOANTRACK_DB_PATH"] = str(Path(td) / "perf.db")

        t0 = time.perf_counter()
        with TestClient(app) as client:
            cold_start_s = round(time.perf_counter() - t0, 3)

            t_w = time.perf_counter()
            assert client.get("/health").status_code == 200
            warm_health_ms = round((time.perf_counter() - t_w) * 1000.0, 2)

            img_bytes = Path("ml/data/test_invoice.png").read_bytes()

            def do_ocr(idx: int):
                t_s = time.perf_counter()
                r = client.post(
                    "/v1/documents/analyze",
                    headers=AUTH_HDR,
                    files={"file": (f"inv_{idx}.png", img_bytes, "image/png")},
                    data={"loan_id": "PERF-001", "document_id": f"PERF-OCR-{idx}", "approved_plan_json": json.dumps(PLAN)},
                )
                return r.status_code, round((time.perf_counter() - t_s) * 1000.0, 2)

            s1, single_ocr_ms = do_ocr(1)

            t_c2 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=2) as ex:
                c2_res = list(ex.map(do_ocr, [2, 3]))
            concurrent_2_ocr_ms = round((time.perf_counter() - t_c2) * 1000.0, 2)

            def do_assess(idx: int):
                t_s = time.perf_counter()
                r = client.post(
                    "/v1/assessments",
                    headers=AUTH_HDR,
                    json={
                        "loan_id": "PERF-001",
                        "beneficiary_ref_id": "BEN-PERF",
                        "document_id": f"PERF-ASSESS-{idx}",
                        "approved_plan": PLAN,
                        "extracted_invoice": {"supplier": {"name": {"value": "Apex Sewing"}}, "invoice": {"number": {"value": f"INV-{idx}"}}, "financial_summary": {"grand_total": {"value": 40000.0}}},
                        "line_items": [{"description": "Industrial sewing machine", "quantity": 1, "unit_price": 40000.0, "line_total": 40000.0}],
                        "ocr_confidence": 0.94,
                    },
                )
                return r.status_code, round((time.perf_counter() - t_s) * 1000.0, 2)

            t_c10 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=10) as ex:
                c10_res = list(ex.map(do_assess, range(10)))
            concurrent_10_assess_ms = round((time.perf_counter() - t_c10) * 1000.0, 2)

            t_db = time.perf_counter()
            r_list = client.get("/v1/assessments?limit=50", headers=AUTH_HDR)
            db_query_ms = round((time.perf_counter() - t_db) * 1000.0, 2)

            out = {
                "cold_start_s": cold_start_s,
                "warm_health_ms": warm_health_ms,
                "single_ocr_upload": {"status": s1, "ms": single_ocr_ms},
                "concurrent_2_ocr": {"total_ms": concurrent_2_ocr_ms, "results": c2_res},
                "concurrent_10_assessments": {"total_ms": concurrent_10_assess_ms, "ok_count": sum(1 for s, _ in c10_res if s == 200)},
                "db_list_query_ms": db_query_ms if r_list.status_code == 200 else None,
            }

            Path("reports/phase15").mkdir(parents=True, exist_ok=True)
            with open("reports/phase15/perf_results.json", "w", encoding="utf-8") as f:
                json.dump(out, f, indent=2)
            print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
