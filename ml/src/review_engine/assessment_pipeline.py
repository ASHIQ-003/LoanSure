"""End-to-end Phase 7 Explainable Review-Priority Assessment Pipeline."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ml.src.review_engine.assessment_schema import ReviewAssessment
from ml.src.review_engine.explanation_generator import generate_reasons
from ml.src.review_engine.priority_rules import assign_priority
from ml.src.review_engine.review_status import determine_review_statuses
from ml.src.review_engine.signal_aggregator import aggregate_signals


class ReviewPriorityEngine:
    def __init__(self, min_ocr_conf: float = 0.70):
        self.min_ocr_conf = min_ocr_conf

    def assess(
        self,
        loan_id: str,
        beneficiary_ref_id: str,
        document_id: str,
        extraction: Dict[str, Any],
        classifications: List[Dict[str, Any]],
        matching_results: List[Dict[str, Any]],
        duplicate_result: Dict[str, Any],
        ocr_confidence: Optional[float] = None,
        human_reviewer_history: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        ts = datetime.now(timezone.utc).isoformat()
        assessment_id = f"ASSESS-{uuid.uuid4().hex[:10].upper()}"

        signals = aggregate_signals(
            extraction=extraction,
            classifications=classifications,
            matching_results=matching_results,
            duplicate_result=duplicate_result,
            ocr_confidence=ocr_confidence,
            min_ocr_conf=self.min_ocr_conf,
        )

        primary_status, all_flags, action, human_req = determine_review_statuses(signals)
        priority = assign_priority(signals)
        reasons = generate_reasons(signals, classifications, matching_results, duplicate_result)

        # Aggregate budget summary from matching results
        budget_summary = {
            "overall_status": signals["budget_validation"],
            "line_checks": [m.get("budget_validation") for m in matching_results if m.get("budget_validation")],
        }

        warnings = list(signals["extraction_warnings"])
        for m in matching_results:
            warnings.extend((m.get("budget_validation") or {}).get("warnings") or [])

        compact_signals = {
            "document_extraction": signals["document_extraction"],
            "purchase_classifications": signals["purchase_classifications"],
            "purpose_matching": signals["purpose_matching_statuses"],
            "duplicate_detection": signals["duplicate_detection"],
            "budget_validation": signals["budget_validation"],
        }

        assessment = ReviewAssessment(
            assessment_id=assessment_id,
            loan_id=loan_id,
            beneficiary_ref_id=beneficiary_ref_id,
            document_id=document_id,
            assessment_timestamp=ts,
            review_status=primary_status,
            review_flags=all_flags,
            priority=priority,
            signals=compact_signals,
            reasons=reasons,
            extraction_results=extraction,
            classification_results=classifications,
            purpose_matching_results=matching_results,
            duplicate_signals=duplicate_result,
            budget_validation=budget_summary,
            warnings=sorted(set(warnings)),
            recommended_action=action,
            human_review_required=human_req,
            final_decision="PENDING",
            human_reviewer_history=list(human_reviewer_history or []),
        )
        return assessment.to_dict()
