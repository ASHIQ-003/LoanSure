"""Member 5 - Verification Logic & Risk Assessment (SIH25149 LoanTrack).

Standalone, rule-based verification layer that sits between:
  * Member 3 (backend loan / submission data), and
  * Member 4 (ML & document intelligence output),
and produces an *advisory* recommendation for the officer dashboard.

Guardrails inherited from the rest of LoanTrack (see CONTRIBUTING.md):
  * Output is a recommendation only. ``final_decision`` is always ``PENDING``.
  * Nothing here auto-approves, auto-rejects or labels anyone as fraudulent.

Typical use::

    from ml.src.verification import verify_submission
    result = verify_submission(raw_loan_payload, raw_ml_payload)
"""

from ml.src.verification.config import VerificationConfig
from ml.src.verification.pipeline import verify_submission

__all__ = ["VerificationConfig", "verify_submission"]
