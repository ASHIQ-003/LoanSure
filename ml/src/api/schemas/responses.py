"""Pydantic response schemas for LoanTrack API."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    device_config: Dict[str, Any]
    models: Dict[str, Any]


class AssessmentResponse(BaseModel):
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
    final_decision: str
    human_reviewer_history: List[Dict[str, Any]]
