"""Experiment A: Exact SHA-256 file hashing and checksum registry."""

import hashlib
from pathlib import Path
from typing import Dict, Optional


def compute_sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_sha256_file(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class ExactHashRegistry:
    """Maps SHA-256 hex digest -> first-seen immutable document_id."""

    def __init__(self):
        self._index: Dict[str, str] = {}

    def register(self, doc_id: str, sha256_hex: str) -> None:
        if sha256_hex and sha256_hex not in self._index:
            self._index[sha256_hex] = doc_id

    def lookup(self, sha256_hex: str) -> Optional[str]:
        return self._index.get(sha256_hex)
