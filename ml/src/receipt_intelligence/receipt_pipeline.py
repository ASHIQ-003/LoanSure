"""Unified Phase 13 Receipt Intelligence Pipeline."""

from typing import Any, Dict, List

from ml.src.ocr.token_schema import PageOCRResult
from ml.src.receipt_intelligence.receipt_extractor import extract_receipt_items


def run_receipt_intelligence(
    pages: List[PageOCRResult],
    document_id: str,
    routing_meta: Dict[str, Any] | None = None,
    prep_meta: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    items = extract_receipt_items(pages)
    return {
        "document_id": document_id,
        "processing_route": (routing_meta or {}).get("processing_route", "v4_receipt_intelligence"),
        "preprocessing_ops": (prep_meta or {}).get("preprocessing_ops", ["preserve_original_geometry"]),
        "line_items": items,
        "warnings": (prep_meta or {}).get("warnings", []),
    }
