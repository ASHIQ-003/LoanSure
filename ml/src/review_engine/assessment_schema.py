"""Schemas for Phase 7 Explainable Review-Priority Engine."""

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


@dataclass
class ReviewReason:
    code: str
    explanation: str
    source: str
    field: Optional[str] = None
    severity: str = "INFO"  # INFO | MEDIUM | HIGH

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ReviewAssessment:
    assessment_id: str
    loan_id: str
    beneficiary_ref_id: str
    document_id: str
    assessment_timestamp: str
    review_status: str
    review_flags: List[str]
    priority: str
    signals: Dict[str, Any]
    reasons: List[Dict[str, Any]]
    extraction_results: Dict[str, Any]
    classification_results: List[Dict[str, Any]]
    purpose_matching_results: List[Dict[str, Any]]
    duplicate_signals: Dict[str, Any]
    budget_validation: Dict[str, Any]
    warnings: List[str]
    recommended_action: str
    human_review_required: bool
    final_decision: str = "PENDING"
    human_reviewer_history: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
