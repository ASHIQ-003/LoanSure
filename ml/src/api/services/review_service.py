"""Review orchestration & persistent SQLite assessment store."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ml.src.api.db.sqlite_store import SQLiteStore
from ml.src.review_engine.assessment_pipeline import ReviewPriorityEngine


class ReviewService:
    def __init__(self, store: Optional[SQLiteStore] = None):
        self.store = store or SQLiteStore()
        self.engine = ReviewPriorityEngine()
        self.model_version = "ReviewPriorityEngine v1.0 (Phase 7, SQLite-backed)"

    def create_assessment(
        self,
        loan_id: str,
        beneficiary_ref_id: str,
        document_id: str,
        extraction: Dict[str, Any],
        classifications: List[Dict[str, Any]],
        matching_results: List[Dict[str, Any]],
        duplicate_result: Dict[str, Any],
        ocr_confidence: Optional[float],
    ) -> Dict[str, Any]:
        res = self.engine.assess(
            loan_id=loan_id,
            beneficiary_ref_id=beneficiary_ref_id,
            document_id=document_id,
            extraction=extraction,
            classifications=classifications,
            matching_results=matching_results,
            duplicate_result=duplicate_result,
            ocr_confidence=ocr_confidence,
        )
        self.store.save_assessment(res)
        return res

    def get_assessment(self, assessment_id: str) -> Optional[Dict[str, Any]]:
        return self.store.get_assessment(assessment_id)

    def record_human_decision(
        self,
        assessment_id: str,
        reviewer_id: str,
        decision: str,
        reason: str,
    ) -> Optional[Dict[str, Any]]:
        ts = datetime.now(timezone.utc).isoformat()
        return self.store.add_human_review(
            assessment_id=assessment_id,
            reviewer_id=reviewer_id,
            decision=decision,
            reason=reason,
            reviewed_at=ts,
        )
