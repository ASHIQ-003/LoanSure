"""Concurrency and resource benchmark for LoanTrack FastAPI (1, 2, 5, 10 concurrent requests)."""

import concurrent.futures
import json
import os
import tempfile
import time
from pathlib import Path

import psutil
from fastapi.testclient import TestClient

from ml.src.api.main import app

AUTH_HDR = {"X-API-Key": "loantrack-dev-key"}
PLAN = {
    "loan_id": "BENCH-001",
    "approved_activity": "Tailoring business",
    "approved_expense_lines": [
        {"line_id": "P1", "description": "Industrial sewing machines", "category": "machinery_equipment", "approved_amount": 50000}
    ],
}


def main():
    tmp_db = Path(tempfile.gettempdir()) / "loantrack_load_bench.db"
    tmp_db.unlink(missing_ok=True)
    os.environ["LOANTRACK_DB_PATH"] = str(tmp_db)
    os.environ["LOANTRACK_RATE_LIMIT_PER_MIN"] = "500"

    proc = psutil.Process()
    t_cold0 = time.perf_counter()
    with TestClient(app) as client:
        cold_start_ms = round((time.perf_counter() - t_cold0) * 1000.0, 2)

        def _post_assessment(i: int):
            t0 = time.perf_counter()
            r = client.post("/v1/assessments", headers=AUTH_HDR, json={
                "loan_id": "BENCH-001",
                "document_id": f"DOC-LOAD-{i}-{time.time_ns()}",
                "approved_plan": PLAN,
                "extracted_invoice": {"document_status": "PROCESSED", "invoice": {"number": {"value": f"INV-{i}"}, "date": {"value": "2026-01-10"}}, "financial_summary": {"grand_total": {"value": 40000}}, "validation": {"arithmetic_status": "CONSISTENT", "warnings": []}},
                "line_items": [{"description": "Industrial sewing machine 550W", "quantity": 1, "unit_price": 40000, "line_total": 40000}],
                "ocr_text": f"Vendor INV-{i} Industrial sewing machine 550W 40000",
                "ocr_confidence": 0.94,
            })
            return r.status_code, (time.perf_counter() - t0) * 1000.0

        # Warm-up
        _post_assessment(0)

        results = {"cold_start_ms": cold_start_ms, "assessments_concurrency": {}, "ocr_concurrency": {}}
        for n in [1, 2, 5, 10]:
            t0 = time.perf_counter()
            with concurrent.futures.ThreadPoolExecutor(max_workers=n) as ex:
                outs = list(ex.map(_post_assessment, range(n)))
            wall_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            lats = [round(x[1], 2) for x in outs]
            ok = sum(1 for x in outs if x[0] == 200)
            results["assessments_concurrency"][str(n)] = {
                "ok": ok,
                "wall_ms": wall_ms,
                "avg_req_ms": round(sum(lats) / len(lats), 2),
                "max_req_ms": max(lats),
                "rss_mb": round(proc.memory_info().rss / (1024 ** 2), 2),
            }

        # Bounded OCR concurrency (1 and 2 simultaneous image uploads)
        img_bytes = Path("ml/data/test_invoice.png").read_bytes()

        def _post_ocr(i: int):
            t0 = time.perf_counter()
            r = client.post(
                "/v1/documents/analyze",
                headers=AUTH_HDR,
                files={"file": (f"inv_{i}.png", img_bytes, "image/png")},
                data={"loan_id": "BENCH-001", "document_id": f"DOC-OCR-{i}-{time.time_ns()}", "approved_plan_json": json.dumps(PLAN)},
            )
            return r.status_code, (time.perf_counter() - t0) * 1000.0

        for n in [1, 2]:
            t0 = time.perf_counter()
            with concurrent.futures.ThreadPoolExecutor(max_workers=n) as ex:
                outs = list(ex.map(_post_ocr, range(n)))
            wall_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            lats = [round(x[1], 2) for x in outs]
            results["ocr_concurrency"][str(n)] = {
                "ok": sum(1 for x in outs if x[0] == 200),
                "wall_ms": wall_ms,
                "avg_req_ms": round(sum(lats) / len(lats), 2),
                "rss_mb": round(proc.memory_info().rss / (1024 ** 2), 2),
            }

    Path("ml/reports/phase9").mkdir(parents=True, exist_ok=True)
    with open("ml/reports/phase9/load_benchmark.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    try:
        tmp_db.unlink(missing_ok=True)
    except PermissionError:
        pass
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
