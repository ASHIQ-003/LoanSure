"""Authentication dependency for authorised LoanTrack reviewer endpoints."""

import os
from fastapi import Header, HTTPException, status

DEV_DEFAULT_KEY = "loantrack-dev-key"


def require_reviewer_auth(x_api_key: str = Header(default="", alias="X-API-Key")) -> str:
    expected = os.environ.get("LOANTRACK_API_KEY", DEV_DEFAULT_KEY)
    if not x_api_key or x_api_key != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid X-API-Key for authorised reviewer access.",
        )
    return "authorised_reviewer"
