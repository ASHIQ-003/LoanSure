"""Candidate retrieval index for LoanTrack Phase 6 duplicate detection."""

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

from ml.src.duplicate_detection.file_hashing import ExactHashRegistry
from ml.src.duplicate_detection.image_hashing import hamming_distance


@dataclass
class EvidenceRecord:
    document_id: str
    sha256: str
    image_hashes: Optional[Dict[str, str]]
    ocr_text: str
    fingerprint: Dict[str, Any]
    submission_timestamp: str = ""
    beneficiary_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class EvidenceIndex:
    """Stores immutable submitted evidence records for fast candidate retrieval."""

    def __init__(self):
        self.records: Dict[str, EvidenceRecord] = {}
        self.exact_registry = ExactHashRegistry()

    def add_record(self, rec: EvidenceRecord) -> None:
        if rec.document_id not in self.records:
            self.records[rec.document_id] = rec
            if rec.sha256:
                self.exact_registry.register(rec.document_id, rec.sha256)

    def find_exact(self, sha256_hex: str) -> Optional[str]:
        return self.exact_registry.lookup(sha256_hex)

    def retrieve_candidates(
        self,
        query: EvidenceRecord,
        max_phash_dist: int = 18,
        top_k: int = 10,
    ) -> List[EvidenceRecord]:
        """Retrieve candidate records sharing visual hash proximity, GSTIN, or invoice number."""
        cands: List[EvidenceRecord] = []
        q_fp = query.fingerprint
        for rid, rec in self.records.items():
            if rid == query.document_id:
                continue
            hit = False
            if query.image_hashes and rec.image_hashes:
                if hamming_distance(query.image_hashes["phash"], rec.image_hashes["phash"]) <= max_phash_dist:
                    hit = True
            r_fp = rec.fingerprint
            if not hit and q_fp.get("invoice_number_norm") and r_fp.get("invoice_number_norm"):
                if q_fp["invoice_number_norm"] == r_fp["invoice_number_norm"]:
                    hit = True
            if not hit and q_fp.get("gstin_norm") and r_fp.get("gstin_norm"):
                if q_fp["gstin_norm"] == r_fp["gstin_norm"]:
                    hit = True
            if not hit and q_fp.get("vendor_norm") and r_fp.get("vendor_norm"):
                if q_fp["vendor_norm"] == r_fp["vendor_norm"]:
                    hit = True
            if hit:
                cands.append(rec)
            if len(cands) >= top_k:
                break
        return cands
