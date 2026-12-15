"""Pydantic request schemas for LoanTrack API."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ApprovedExpenseLineIn(BaseModel):
    line_id: str
    description: str
    category: str = ""
    approved_amount: Optional[float] = None
    previously_verified_amount: float = 0.0
    restrictions: List[str] = Field(default_factory=list)


class ApprovedProjectPlanIn(BaseModel):
    loan_id: str
    approved_activity: str
    approved_expense_lines: List[ApprovedExpenseLineIn] = Field(default_factory=list)
    overall_approved_budget: Optional[float] = None
    overall_previously_verified: float = 0.0


class PreExtractedLineItemIn(BaseModel):
    description: str
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    line_total: Optional[float] = None
    ocr_confidence: Optional[float] = None


class AssessmentRequest(BaseModel):
    loan_id: str
    beneficiary_ref_id: str = "BEN-PSEUDO"
    document_id: str
    approved_plan: ApprovedProjectPlanIn
    extracted_invoice: Dict[str, Any]
    line_items: List[PreExtractedLineItemIn] = Field(default_factory=list)
    ocr_text: str = ""
    ocr_confidence: Optional[float] = None


class HumanReviewDecisionRequest(BaseModel):
    reviewer_id: str = Field(..., min_length=2)
    decision: Literal[
        "VERIFIED",
        "ADDITIONAL_INFORMATION_REQUESTED",
        "REJECTED_AFTER_HUMAN_REVIEW",
        "ESCALATED",
    ]
    reason: str = Field(..., min_length=3)


class FieldInspectionRequest(BaseModel):
    inspector_id: str = Field(..., min_length=2)
    district_block: Optional[str] = None
    gps_coordinates: Optional[str] = None
    asset_present: bool = False
    serial_matches: bool = False
    premises_active: bool = False
    site_photo_doc_id: Optional[str] = None
    notes: str = Field(..., min_length=3)


class NotificationReadUpdateRequest(BaseModel):
    is_read: bool = True
