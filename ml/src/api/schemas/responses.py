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
    priority: Optional[str] = None
    signals: Optional[Dict[str, Any]] = None
    reasons: Optional[List[Dict[str, Any]]] = None
    extraction_results: Dict[str, Any]
    classification_results: List[Dict[str, Any]]
    purpose_matching_results: List[Dict[str, Any]]
    duplicate_signals: Optional[Dict[str, Any]] = None
    budget_validation: Dict[str, Any]
    warnings: List[str]
    recommended_action: str
    human_review_required: bool
    final_decision: str
    human_reviewer_history: List[Dict[str, Any]]
    beneficiary_notice: Optional[str] = None
    verification_result: Optional[Dict[str, Any]] = None


class DocumentEventOut(BaseModel):
    event_id: str
    document_id: str
    assessment_id: Optional[str] = None
    loan_id: Optional[str] = None
    beneficiary_ref_id: str
    event_type: str
    stage: str
    status: str
    actor_id: str
    actor_role: str
    summary: str
    details: Dict[str, Any] = {}
    created_at: str


class DocumentTimelineResponse(BaseModel):
    document_id: str
    loan_id: Optional[str] = None
    beneficiary_ref_id: str
    current_stage: str
    events: List[DocumentEventOut]


class NotificationOut(BaseModel):
    notification_id: str
    recipient_user_id: Optional[str] = None
    recipient_role: str
    beneficiary_ref_id: Optional[str] = None
    loan_id: Optional[str] = None
    document_id: Optional[str] = None
    assessment_id: Optional[str] = None
    event_type: str
    severity: str
    title: str
    message: str
    action_url: Optional[str] = None
    is_read: bool
    read_at: Optional[str] = None
    read_by: Optional[str] = None
    created_at: str


class NotificationListResponse(BaseModel):
    total: int
    unread_count: int
    items: List[NotificationOut]


class UnreadCountResponse(BaseModel):
    unread_count: int


class NotificationReadResponse(BaseModel):
    notification_id: str
    is_read: bool
    read_at: Optional[str] = None
    read_by: Optional[str] = None


class MarkAllReadResponse(BaseModel):
    updated_count: int
