"""Guardrails inherited from the rest of LoanTrack (see CONTRIBUTING.md):
  * Output is a recommendation only. ``final_decision`` is always ``PENDING``.
  * Nothing here auto-approves, auto-rejects or labels anyone as fraudulent.

Typical use::

    from ml.src.verification import verify_submission
    result = verify_submission(raw_loan_payload, raw_ml_payload)
"""

from ml.src.verification.config import VerificationConfig
from ml.src.verification.pipeline import verify_submission

__all__ = ["VerificationConfig", "verify_submission"]
