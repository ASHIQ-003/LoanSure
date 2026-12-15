"""Tunable thresholds and shared constants for Member 5 verification."""

from dataclasses import dataclass
from typing import Dict, Tuple

SCHEMA_VERSION = "1.0"
ACTOR = "system:member5-verification"

# Decision statuses (the only three values the dashboard should ever receive).
RECOMMEND_APPROVE = "RECOMMEND_APPROVE"
FLAG_FOR_REVIEW = "FLAG_FOR_REVIEW"
RECOMMEND_REJECT = "RECOMMEND_REJECT"

SEVERITY_RANK: Dict[str, int] = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}


@dataclass(frozen=True)
class VerificationConfig:
    """All thresholds in one place. Override per call: ``VerificationConfig(min_ml_confidence=0.8)``."""

    # --- amounts -----------------------------------------------------------------
    # Rupee slack so rounding noise (e.g. 100000.004) is not reported as over-utilisation.
    amount_tolerance: float = 1.0
    # Max % gap allowed between the beneficiary's submitted amount and the invoice total read by ML.
    document_amount_tolerance_pct: float = 2.0

    # --- ML confidence (mirrors ml/configs/review_engine.yaml) -------------------
    min_ml_confidence: float = 0.70          # below this -> LOW_ML_CONFIDENCE (MEDIUM)
    borderline_ml_confidence: float = 0.80   # below this -> BORDERLINE_ML_CONFIDENCE (LOW)

    # --- suspicious / edited document score (0..1, higher = more suspicious) -----
    suspicious_score_high: float = 0.80
    suspicious_score_medium: float = 0.50
    # Duplicate confidence at/above this is treated as a strong duplicate.
    duplicate_confidence_high: float = 0.85

    # --- purpose check -----------------------------------------------------------
    # Share of the submission (by amount, else by item count) that may mismatch before it is
    # treated as a clear mismatch (HIGH) instead of a partial one (MEDIUM).
    purpose_mismatch_high_share: float = 0.50

    # --- unusual patterns --------------------------------------------------------
    repeat_amount_min_prior: int = 2         # same amount seen this many times before -> flag
    split_window_days: int = 7               # window for split-billing detection
    split_min_count: int = 3                 # submissions (incl. current) inside the window

    # --- documents ---------------------------------------------------------------
    default_required_documents: Tuple[str, ...] = ("invoice",)
