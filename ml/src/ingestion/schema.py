"""Canonical internal schema for LoanTrack document & purchase records."""

from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any


@dataclass
class LineItemRecord:
    description: str
    normalized_description: str = ""
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    line_total: Optional[float] = None
    hsn_sac: Optional[str] = None
    tax_rate: Optional[float] = None


@dataclass
class CanonicalDocumentRecord:
    record_id: str
    document_id: str
    source_dataset: str
    origin: str  # "real" | "synthetic"
    split: str  # "train" | "val" | "test"
    language: str = "en"
    image_path: str = ""
    full_text_gt: Optional[str] = None
    document_type: str = "invoice"
    supplier_name: Optional[str] = None
    supplier_gstin: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    subtotal: Optional[float] = None
    tax_amount: Optional[float] = None
    invoice_total: Optional[float] = None
    currency: str = "INR"
    line_items: List[LineItemRecord] = field(default_factory=list)
    has_full_transcript: bool = False
    has_bboxes: bool = False
    has_field_labels: bool = False
    has_line_item_labels: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
