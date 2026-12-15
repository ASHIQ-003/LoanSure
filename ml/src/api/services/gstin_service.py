"""Indian GSTIN offline format/checksum validator with optional live GSP API lookup."""

from __future__ import annotations

import os
import re
from typing import Any, Dict

import httpx

GSTIN_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")
GSTIN_CHARSET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _compute_checksum(first14: str) -> str:
    factor = 1
    total = 0
    mod = len(GSTIN_CHARSET)
    for ch in first14:
        cp = GSTIN_CHARSET.find(ch)
        if cp < 0:
            return ""
        addend = factor * cp
        factor = 1 if factor == 2 else 2
        addend = (addend // mod) + (addend % mod)
        total += addend
    remainder = total % mod
    return GSTIN_CHARSET[(mod - remainder) % mod]


def verify_gstin(raw_gstin: str) -> Dict[str, Any]:
    normalized = (raw_gstin or "").strip().upper().replace(" ", "")
    if not normalized or not GSTIN_REGEX.match(normalized):
        return {
            "gstin": normalized or None,
            "valid_format": False,
            "valid_checksum": False,
            "state_code": None,
            "is_tamil_nadu": False,
            "live_lookup": False,
            "status": "INVALID_FORMAT",
        }

    valid_checksum = _compute_checksum(normalized[:14]) == normalized[14]
    state_code = normalized[:2]
    is_tn = state_code == "33"

    if not valid_checksum:
        return {
            "gstin": normalized,
            "valid_format": True,
            "valid_checksum": False,
            "state_code": state_code,
            "is_tamil_nadu": is_tn,
            "live_lookup": False,
            "status": "CHECKSUM_MISMATCH",
        }

    api_url = os.getenv("GSTN_API_URL", "").strip()
    api_key = os.getenv("GSTN_API_KEY", "").strip()
    if api_url and api_key:
        try:
            url = f"{api_url.rstrip('/')}/{normalized}"
            resp = httpx.get(
                url,
                headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
                timeout=8.0,
            )
            if resp.status_code == 200:
                payload = resp.json()
                return {
                    "gstin": normalized,
                    "valid_format": True,
                    "valid_checksum": True,
                    "state_code": state_code,
                    "is_tamil_nadu": is_tn,
                    "live_lookup": True,
                    "status": "LIVE_VERIFIED",
                    "taxpayer": payload,
                }
            return {
                "gstin": normalized,
                "valid_format": True,
                "valid_checksum": True,
                "state_code": state_code,
                "is_tamil_nadu": is_tn,
                "live_lookup": True,
                "status": f"LIVE_HTTP_{resp.status_code}",
            }
        except Exception as exc:
            return {
                "gstin": normalized,
                "valid_format": True,
                "valid_checksum": True,
                "state_code": state_code,
                "is_tamil_nadu": is_tn,
                "live_lookup": False,
                "status": "LIVE_LOOKUP_FAILED_FALLBACK_OFFLINE",
                "error": str(exc),
            }

    return {
        "gstin": normalized,
        "valid_format": True,
        "valid_checksum": True,
        "state_code": state_code,
        "is_tamil_nadu": is_tn,
        "live_lookup": False,
        "status": "OFFLINE_FORMAT_VERIFIED",
    }
