"""Authentication and actor-context dependencies for LoanTrack API endpoints."""

import hmac
import os
from dataclasses import dataclass
from typing import Literal, Optional

from fastapi import Depends, Header, HTTPException, status

DEV_DEFAULT_KEY = "loantrack-dev-key"
ActorRole = Literal["BENEFICIARY", "OFFICIAL", "ADJUDICATOR"]


@dataclass(frozen=True)
class ActorContext:
    actor_id: str
    role: ActorRole
    beneficiary_ref_id: Optional[str] = None
    is_direct_api: bool = False

    @property
    def is_beneficiary(self) -> bool:
        return self.role == "BENEFICIARY"


def require_reviewer_auth(x_api_key: str = Header(default="", alias="X-API-Key")) -> str:
    demo_mode = os.environ.get("LOANTRACK_DEMO_MODE", "true").strip().lower() != "false"
    expected = os.environ.get("LOANTRACK_API_KEY", DEV_DEFAULT_KEY if demo_mode else "")
    if not expected or not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid X-API-Key for authorised reviewer access.",
        )
    return "authorised_reviewer"


def get_actor_context(
    _auth: str = Depends(require_reviewer_auth),
    x_actor_id: str = Header(default="", alias="X-Actor-Id"),
    x_actor_role: str = Header(default="", alias="X-Actor-Role"),
    x_beneficiary_ref_id: str = Header(default="", alias="X-Beneficiary-Ref-Id"),
) -> ActorContext:
    """Resolve verified caller role and beneficiary scope from trusted proxy headers."""
    raw_role = x_actor_role.strip().upper()
    if not raw_role:
        # Preserve backward compatibility for direct API clients authenticated with X-API-Key.
        return ActorContext(
            actor_id=x_actor_id.strip() or _auth,
            role="OFFICIAL",
            beneficiary_ref_id=None,
            is_direct_api=True,
        )

    if raw_role not in ("BENEFICIARY", "OFFICIAL", "ADJUDICATOR"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid actor role.")

    role: ActorRole = raw_role  # type: ignore[assignment]
    if role == "BENEFICIARY":
        ben_id = (x_beneficiary_ref_id or x_actor_id).strip()
        if not ben_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Beneficiary reference required.")
        return ActorContext(actor_id=x_actor_id.strip() or ben_id, role="BENEFICIARY", beneficiary_ref_id=ben_id)

    return ActorContext(actor_id=x_actor_id.strip() or role, role=role, beneficiary_ref_id=None)


def enforce_beneficiary_scope(actor: ActorContext, resource_beneficiary_id: Optional[str]) -> None:
    """Reject cross-beneficiary access (IDOR) when the caller is scoped as a beneficiary."""
    if actor.is_beneficiary:
        if not resource_beneficiary_id or resource_beneficiary_id != actor.beneficiary_ref_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: resource belongs to a different beneficiary.",
            )
