"""End-to-end Phase 3 structured invoice & line-item extraction pipeline."""

from typing import Any, Dict, List, Optional

from ml.src.extraction.financial_validator import validate_financial_consistency
from ml.src.extraction.header_extractor import extract_headers
from ml.src.extraction.row_clustering import cluster_tokens_into_rows
from ml.src.extraction.table_extractor import extract_line_items
from ml.src.ocr.token_schema import PageOCRResult


def extract_invoice_from_ocr(
    pages: List[PageOCRResult],
    document_id: str,
    remaining_budget: Optional[float] = None,
) -> Dict[str, Any]:
    """Convert normalized multi-page OCR results into validated LoanTrack invoice JSON."""
    if not pages or all(len(p.tokens) == 0 for p in pages):
        return {
            "document_id": document_id,
            "document_status": "UNREADABLE_OR_EMPTY",
            "page_count": len(pages) if pages else 0,
            "supplier": {"name": {"value": None, "confidence": None}, "gstin": {"value": None, "confidence": None}},
            "invoice": {"number": {"value": None, "confidence": None}, "date": {"value": None, "confidence": None}, "currency": "INR"},
            "line_items": [],
            "financial_summary": {"subtotal": {"value": None}, "tax": {"value": None}, "grand_total": {"value": None}},
            "validation": {"arithmetic_status": "INSUFFICIENT_DATA", "budget_status": "NOT_CHECKED", "warnings": ["No OCR tokens detected"]},
        }

    all_rows = []
    for page in pages:
        page_rows = cluster_tokens_into_rows(page.tokens)
        all_rows.extend(page_rows)

    headers = extract_headers(all_rows)
    # Extract line items per page (prevents cross-page header/table collisions) and aggregate
    line_items = []
    for page in pages:
        p_rows = cluster_tokens_into_rows(page.tokens)
        line_items.extend(extract_line_items(p_rows))

    line_item_dicts = [li.to_dict() for li in line_items]

    sub_val = headers["subtotal"].value
    tax_val = headers["tax_amount"].value
    grand_val = headers["grand_total"].value

    validation = validate_financial_consistency(
        line_items=line_item_dicts,
        subtotal=sub_val,
        tax_amount=tax_val,
        grand_total=grand_val,
        remaining_budget=remaining_budget,
    )

    return {
        "document_id": document_id,
        "document_status": "PROCESSED",
        "page_count": len(pages),
        "supplier": {
            "name": headers["supplier_name"].to_dict(),
            "gstin": headers["supplier_gstin"].to_dict(),
        },
        "invoice": {
            "number": headers["invoice_number"].to_dict(),
            "date": headers["invoice_date"].to_dict(),
            "currency": headers["currency"],
        },
        "line_items": line_item_dicts,
        "financial_summary": {
            "subtotal": headers["subtotal"].to_dict(),
            "tax": headers["tax_amount"].to_dict(),
            "grand_total": headers["grand_total"].to_dict(),
        },
        "validation": validation,
    }
