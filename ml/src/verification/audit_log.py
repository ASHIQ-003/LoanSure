"""Verification history / audit log builder.

Each entry is a plain dict (JSON-ready) with a UTC timestamp, the step that ran, its outcome and
structured details. Entries are hash-chained (``prev_hash`` -> ``entry_hash``) so that any later
edit, deletion or re-ordering of the stored history is detectable with ``verify_audit_chain``.

Persisting the entries (DB table / Firestore) is Member 3's job; this module only builds them.
"""

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence

from ml.src.verification.config import ACTOR

# Step names used by pipeline.py (dashboard can filter on these)
STEP_INPUTS = "INPUTS_NORMALIZED"
STEP_PURPOSE = "PURPOSE_CHECK"
STEP_UTILISATION = "UTILISATION_CHECK"
STEP_ML = "ML_INTEGRATION"
STEP_FLAGS = "RISK_FLAGS"
STEP_DECISION = "DECISION_RECOMMENDED"

GENESIS_HASH = "0" * 64
Clock = Callable[[], datetime]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _hash_entry(entry: Dict[str, Any]) -> str:
    body = {k: v for k, v in entry.items() if k != "entry_hash"}
    blob = json.dumps(body, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class AuditTrail:
    """Append-only builder. Pass ``clock`` in tests for deterministic timestamps."""

    def __init__(self, loan_id: str, document_id: Optional[str] = None, clock: Optional[Clock] = None, actor: str = ACTOR):
        self.loan_id = loan_id
        self.document_id = document_id
        self._clock = clock or _utc_now
        self._actor = actor
        self._entries: List[Dict[str, Any]] = []

    def record(self, step: str, outcome: str, message: str, details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        entry: Dict[str, Any] = {
            "seq": len(self._entries) + 1,
            "timestamp": self._clock().astimezone(timezone.utc).isoformat(),
            "loan_id": self.loan_id,
            "document_id": self.document_id,
            "step": step,
            "outcome": outcome,
            "message": message,
            "actor": self._actor,
            "details": details or {},
            "prev_hash": self._entries[-1]["entry_hash"] if self._entries else GENESIS_HASH,
        }
        entry["entry_hash"] = _hash_entry(entry)
        self._entries.append(entry)
        return entry

    @property
    def entries(self) -> List[Dict[str, Any]]:
        return [dict(e) for e in self._entries]


def verify_audit_chain(entries: Sequence[Dict[str, Any]]) -> bool:
    """True when sequence numbers, links and hashes are all intact."""
    prev = GENESIS_HASH
    for idx, entry in enumerate(entries, start=1):
        if entry.get("seq") != idx or entry.get("prev_hash") != prev or entry.get("entry_hash") != _hash_entry(entry):
            return False
        prev = entry["entry_hash"]
    return True
