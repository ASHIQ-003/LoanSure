"""API-ready Duplicate Evidence Detection inference with immutable audit trail."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from ml.src.duplicate_detection.candidate_retrieval import EvidenceIndex, EvidenceRecord
from ml.src.duplicate_detection.file_hashing import compute_sha256_file
from ml.src.duplicate_detection.hybrid_detector import evaluate_pair_hybrid
from ml.src.duplicate_detection.image_hashing import compute_image_hashes
from ml.src.duplicate_detection.invoice_fingerprint import build_invoice_fingerprint


class DuplicateEvidenceDetector:
    def __init__(self, config_path: str = "ml/models/duplicate_detection/best_duplicate_config.json"):
        self.index = EvidenceIndex()
        self.audit_log: List[Dict[str, Any]] = []
        p = Path(config_path)
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            self.phash_max_dist = int(cfg.get("phash_max_dist", 10))
            self.ocr_high_sim = float(cfg.get("ocr_high_sim", 0.88))
        else:
            self.phash_max_dist = 10
            self.ocr_high_sim = 0.88

    def check_and_register(
        self,
        document_id: str,
        file_path: Optional[str],
        ocr_text: str,
        extracted_invoice: Dict[str, Any],
        beneficiary_id: str = "",
        register: bool = True,
    ) -> Dict[str, Any]:
        ts = datetime.now(timezone.utc).isoformat()
        sha256 = compute_sha256_file(file_path) if file_path and Path(file_path).exists() else ""
        img_hashes = compute_image_hashes(file_path) if file_path and Path(file_path).exists() else None
        fp = build_invoice_fingerprint(extracted_invoice)

        query = EvidenceRecord(
            document_id=document_id,
            sha256=sha256,
            image_hashes=img_hashes,
            ocr_text=ocr_text or "",
            fingerprint=fp,
            submission_timestamp=ts,
            beneficiary_id=beneficiary_id,
        )

        # 1. Exact SHA-256 lookup
        exact_match_id = self.index.find_exact(sha256) if sha256 else None
        if exact_match_id and exact_match_id != document_id:
            res = {
                "current_document_id": document_id,
                "status": "EXACT_DUPLICATE",
                "matched_document_id": exact_match_id,
                "score": 1.0,
                "signals": {"sha256_match": True},
                "explanation": ["Exact SHA-256 file checksum matches previously submitted evidence."],
                "suggested_action": "Review both submissions; do not auto-reject.",
                "human_review_required": True,
                "timestamp": ts,
            }
        else:
            # 2. Candidate retrieval + hybrid comparison
            cands = self.index.retrieve_candidates(query, max_phash_dist=max(18, self.phash_max_dist + 6))
            best_res = None
            priority = {"EXACT_DUPLICATE": 5, "VISUAL_NEAR_DUPLICATE": 4, "CONTENT_NEAR_DUPLICATE": 3, "POSSIBLE_DUPLICATE": 2, "NO_MATCH_FOUND": 1, "INSUFFICIENT_INFORMATION": 0}
            for cand in cands:
                cmp_res = evaluate_pair_hybrid(
                    query,
                    cand,
                    phash_max_dist=self.phash_max_dist,
                    ocr_high_sim=self.ocr_high_sim,
                )
                if best_res is None or (priority[cmp_res["status"]], cmp_res["score"]) > (priority[best_res["status"]], best_res["score"]):
                    best_res = cmp_res

            if best_res is None:
                # Check if query itself has enough info
                if not img_hashes and len((ocr_text or "").split()) < 5:
                    res = {
                        "current_document_id": document_id,
                        "status": "INSUFFICIENT_INFORMATION",
                        "matched_document_id": None,
                        "score": 0.0,
                        "signals": {},
                        "explanation": ["Evidence lacks image hash and sufficient OCR text for comparison."],
                        "suggested_action": "Request clearer document upload.",
                        "human_review_required": True,
                        "timestamp": ts,
                    }
                else:
                    res = {
                        "current_document_id": document_id,
                        "status": "NO_MATCH_FOUND",
                        "matched_document_id": None,
                        "score": 0.0,
                        "signals": {},
                        "explanation": ["No matching duplicate evidence found in indexed records."],
                        "suggested_action": "Proceed with standard verification.",
                        "human_review_required": False,
                        "timestamp": ts,
                    }
            else:
                res = {
                    "current_document_id": document_id,
                    "status": best_res["status"],
                    "matched_document_id": best_res["matched_document_id"],
                    "score": best_res["score"],
                    "signals": best_res["signals"],
                    "explanation": best_res["explanation"],
                    "suggested_action": "Compare both documents side-by-side before approval." if best_res["human_review_required"] else "Proceed.",
                    "human_review_required": best_res["human_review_required"],
                    "timestamp": ts,
                }

        if register:
            self.index.add_record(query)
        self.audit_log.append(res)
        return res
