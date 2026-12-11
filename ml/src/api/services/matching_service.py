"""Loan-purpose matching service wrapping Phase 5 LoanPurposeMatcher."""

from typing import Any, Dict, List, Optional
from ml.src.matching.inference import LoanPurposeMatcher


class MatchingService:
    def __init__(self):
        self.matcher = LoanPurposeMatcher()
        self.model_version = "HybridMatcher (Phase 5)"

    def match_items(
        self,
        plan_dict: Dict[str, Any],
        document_id: str,
        line_items: List[Dict[str, Any]],
        classifications: List[Dict[str, Any]],
        duplicate_status: str = "NO_MATCH_FOUND",
        default_ocr_conf: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for idx, (item, cls_res) in enumerate(zip(line_items, classifications)):
            amt = item.get("line_total")
            if amt is None:
                amt = item.get("amount")
            ev = {
                "document_id": document_id,
                "line_item_id": f"ITEM-{idx + 1:03d}",
                "description": item.get("description", ""),
                "amount": amt,
                "quantity": item.get("quantity"),
                "predicted_category": cls_res.get("predicted_category"),
                "classification_confidence": cls_res.get("confidence"),
                "ocr_confidence": item.get("ocr_confidence") or item.get("extraction_confidence") or default_ocr_conf,
                "duplicate_status": duplicate_status,
            }
            results.append(self.matcher.assess_purchase(plan_dict, ev))
        return results
