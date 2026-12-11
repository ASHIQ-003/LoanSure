# LoanTrack ML API — Windows Local Development & Integration Guide

## Running Locally (Windows PowerShell)
```powershell
cd "c:\Users\ASHIQ RAHMAN\OneDrive\Desktop\LoanTrack"
$env:HF_HOME = "C:\LoanTrack_cache\huggingface"
$env:HF_HUB_CACHE = "C:\LoanTrack_cache\huggingface\hub"
$env:PYTHONPATH = "."
$env:LOANTRACK_API_KEY = "loantrack-dev-key"
C:\LoanTrack_envs\loantrack-torch\Scripts\python.exe -m uvicorn ml.src.api.main:app --host 127.0.0.1 --port 8000
```

## Swagger / OpenAPI Documentation
Once running, open:
- `http://127.0.0.1:8000/docs` (Interactive Swagger UI)
- `http://127.0.0.1:8000/openapi.json` (OpenAPI 3.x schema)

## Example: Pre-Extracted Assessment (`POST /v1/assessments`)
```json
{
  "loan_id": "DEMO-001",
  "beneficiary_ref_id": "BEN-101",
  "document_id": "INV-101",
  "approved_plan": {
    "loan_id": "DEMO-001",
    "approved_activity": "Tailoring business",
    "approved_expense_lines": [
      {
        "line_id": "PLAN-001",
        "description": "Industrial sewing machines",
        "category": "machinery_equipment",
        "approved_amount": 50000,
        "restrictions": ["no domestic consumer electronics"]
      }
    ]
  },
  "extracted_invoice": {
    "document_status": "PROCESSED",
    "invoice": {"number": {"value": "INV-101"}, "date": {"value": "2026-01-10"}},
    "financial_summary": {"grand_total": {"value": 40000}},
    "validation": {"arithmetic_status": "CONSISTENT", "warnings": []}
  },
  "line_items": [
    {"description": "Industrial sewing machine 550W", "quantity": 1, "unit_price": 40000, "line_total": 40000}
  ],
  "ocr_confidence": 0.94
}
```
