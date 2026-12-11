"""Unified V3 Table Intelligence Pipeline (table detection -> columns -> rows -> numerics -> validation)."""

from typing import Any, Dict, List

from ml.src.extraction.row_clustering import cluster_tokens_into_rows
from ml.src.extraction.table_extractor import extract_line_items
from ml.src.ocr.token_schema import PageOCRResult
from ml.src.table_intelligence.column_detector import compute_column_intervals
from ml.src.table_intelligence.numeric_extractor import extract_row_fields
from ml.src.table_intelligence.row_reconstructor import reconstruct_table_rows
from ml.src.table_intelligence.row_validator import validate_line_item_arithmetic
from ml.src.table_intelligence.table_detector import detect_table_bounds


def extract_table_v3(pages: List[PageOCRResult], document_id: str = "") -> List[Dict[str, Any]]:
    """Reconstruct table line items with interval columns, wrapped grouping, and arithmetic checks."""
    all_items: List[Dict[str, Any]] = []

    for page in pages:
        if not page.tokens:
            continue
        rows = cluster_tokens_into_rows(page.tokens, y_tolerance_ratio=0.55)
        header_idx, footer_idx, header_cols = detect_table_bounds(rows)

        if header_idx is None or not header_cols:
            # Fallback to V1 heuristic parser for headerless/thermal receipts
            fallback_items = extract_line_items(rows)
            for it in fallback_items:
                d = it.to_dict()
                d["row_validation"] = validate_line_item_arithmetic(d)
                all_items.append(d)
            continue

        body_rows = rows[header_idx + 1 : footer_idx]
        intervals = compute_column_intervals(header_cols, body_rows, page_width=float(page.width or 2000.0))
        reconstructed = reconstruct_table_rows(page.tokens, header_idx, footer_idx, intervals, y_tolerance_ratio=0.55)

        for row, buckets in reconstructed:
            fields = extract_row_fields(buckets)
            has_any_num = any(v is not None for v in (fields["quantity"], fields["unit_price"], fields["line_total"]))
            if not fields["description"] or not has_any_num:
                continue
            item = {
                "description": fields["description"],
                "hsn_sac": fields["hsn_sac"],
                "quantity": fields["quantity"],
                "unit": fields["unit"],
                "unit_price": fields["unit_price"],
                "discount": fields["discount"],
                "tax_pct": fields["tax_pct"],
                "tax_amount": fields["tax_amount"],
                "line_total": fields["line_total"],
                "extraction_confidence": row.avg_confidence,
                "bbox": row.bbox,
                "extraction_method": "v3_interval_table_reconstruction",
                "field_provenance": fields["field_provenance"],
            }
            item["row_validation"] = validate_line_item_arithmetic(item)
            all_items.append(item)

    return all_items
