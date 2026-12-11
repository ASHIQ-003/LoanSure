"""Input/output data contracts for Phase 5 Loan-Purpose Matching."""

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


VALID_MATCH_STATUSES = {
    "ALIGNED",
    "POSSIBLY_ALIGNED",
    "NOT_MATCHED_TO_PROVIDED_PLAN",
    "INSUFFICIENT_INFORMATION",
}


@dataclass
class ApprovedExpenseLine:
    line_id: str
    description: str
    category: str = ""
    approved_amount: Optional[float] = None
    previously_verified_amount: float = 0.0
    restrictions: List[str] = field(default_factory=list)


@dataclass
class ApprovedProjectPlan:
    loan_id: str
    approved_activity: str
    approved_expense_lines: List[ApprovedExpenseLine] = field(default_factory=list)
    overall_approved_budget: Optional[float] = None
    overall_previously_verified: float = 0.0

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ApprovedProjectPlan":
        lines = [
            ApprovedExpenseLine(
                line_id=str(li.get("line_id", f"PLAN-{i+1:03d}")),
                description=str(li.get("description", "")),
                category=str(li.get("category", "")),
                approved_amount=li.get("approved_amount"),
                previously_verified_amount=float(li.get("previously_verified_amount", 0.0) or 0.0),
                restrictions=list(li.get("restrictions") or []),
            )
            for i, li in enumerate(data.get("approved_expense_lines") or [])
        ]
        return cls(
            loan_id=str(data.get("loan_id", "UNKNOWN")),
            approved_activity=str(data.get("approved_activity", "")),
            approved_expense_lines=lines,
            overall_approved_budget=data.get("overall_approved_budget"),
            overall_previously_verified=float(data.get("overall_previously_verified", 0.0) or 0.0),
        )


@dataclass
class PurchaseEvidence:
    document_id: str
    line_item_id: str
    description: str
    amount: Optional[float] = None
    quantity: Optional[float] = None
    predicted_category: Optional[str] = None
    classification_confidence: Optional[float] = None
    ocr_confidence: Optional[float] = None
    duplicate_status: str = "NO_MATCH_FOUND"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PurchaseEvidence":
        return cls(
            document_id=str(data.get("document_id", "DOC-UNKNOWN")),
            line_item_id=str(data.get("line_item_id", "ITEM-001")),
            description=str(data.get("description", "")),
            amount=data.get("amount"),
            quantity=data.get("quantity"),
            predicted_category=data.get("predicted_category"),
            classification_confidence=data.get("classification_confidence"),
            ocr_confidence=data.get("ocr_confidence"),
            duplicate_status=str(data.get("duplicate_status", "NO_MATCH_FOUND")),
        )


@dataclass
class PurposeMatchResult:
    status: str
    matched_expense_line: Optional[str]
    purchase_description: str
    matching_signals: List[str]
    confidence_score: Optional[float]
    budget_validation: Dict[str, Any]
    human_review_required: bool
    source_evidence: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
