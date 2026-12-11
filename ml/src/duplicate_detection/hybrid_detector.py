"""Experiment E: Explainable Hybrid Duplicate Evidence Detector."""

from typing import Any, Dict, List, Optional

from ml.src.duplicate_detection.candidate_retrieval import EvidenceRecord
from ml.src.duplicate_detection.image_hashing import perceptual_similarity
from ml.src.duplicate_detection.invoice_fingerprint import compare_fingerprints
from ml.src.duplicate_detection.ocr_similarity import compute_ocr_similarity


def evaluate_pair_hybrid(
    query: EvidenceRecord,
    cand: EvidenceRecord,
    phash_max_dist: int = 10,
    ocr_high_sim: float = 0.88,
    ocr_possible_sim: float = 0.72,
    min_ocr_tokens: int = 5,
) -> Dict[str, Any]:
    """
    Compare query against a single candidate EvidenceRecord.
    Distinguishes true duplicates from hard negatives (same vendor/template/amount, different invoice).
    """
    # 1. Exact SHA-256
    sha_match = bool(query.sha256 and cand.sha256 and query.sha256 == cand.sha256)
    if sha_match:
        return {
            "status": "EXACT_DUPLICATE",
            "matched_document_id": cand.document_id,
            "score": 1.0,
            "signals": {
                "sha256_match": True,
                "perceptual_similarity": 1.0,
                "ocr_text_similarity": 1.0,
                "invoice_number_match": True,
                "vendor_gstin_match": True,
            },
            "explanation": ["Exact SHA-256 file checksum matches previously submitted evidence."],
            "human_review_required": True,
        }

    # Check sufficiency
    q_toks = len((query.ocr_text or "").split())
    c_toks = len((cand.ocr_text or "").split())
    has_img = bool(query.image_hashes and cand.image_hashes)
    if not has_img and (q_toks < min_ocr_tokens or c_toks < min_ocr_tokens):
        return {
            "status": "INSUFFICIENT_INFORMATION",
            "matched_document_id": None,
            "score": 0.0,
            "signals": {"sha256_match": False},
            "explanation": ["Insufficient image hash and OCR text tokens for reliable duplicate comparison."],
            "human_review_required": True,
        }

    # 2. Perceptual visual similarity
    vis = perceptual_similarity(query.image_hashes, cand.image_hashes) if has_img else {"phash_dist": 64, "combined_visual_sim": 0.0}
    # 3. OCR text similarity
    ocr_sim = compute_ocr_similarity(query.ocr_text, cand.ocr_text)
    # 4. Structured invoice fingerprint
    fp_cmp = compare_fingerprints(query.fingerprint, cand.fingerprint)

    vis_sim = vis["combined_visual_sim"]
    p_dist = vis["phash_dist"]
    txt_sim = ocr_sim["ocr_text_similarity"]
    fp_score = fp_cmp["fingerprint_score"]

    signals = {
        "sha256_match": False,
        "perceptual_similarity": vis_sim,
        "phash_distance": p_dist,
        "ocr_text_similarity": txt_sim,
        "fingerprint_score": fp_score,
        "invoice_number_match": fp_cmp["invoice_number_match"],
        "invoice_number_conflict": fp_cmp["invoice_number_conflict"],
        "vendor_gstin_match": fp_cmp["gstin_match"],
        "total_match": fp_cmp["total_match"],
        "total_conflict": fp_cmp["total_conflict"],
    }

    explanations: List[str] = []

    # Guard against hard negatives: explicit invoice number conflict OR strong total conflict
    if fp_cmp["invoice_number_conflict"]:
        # Even if same template looks visually similar, different invoice numbers mean different transactions!
        if p_dist <= 4 and txt_sim >= ocr_high_sim:
            explanations.append("Image and text are nearly identical, but invoice numbers differ (possible OCR misread or re-numbered copy).")
            return {
                "status": "POSSIBLE_DUPLICATE",
                "matched_document_id": cand.document_id,
                "score": round(0.5 * vis_sim + 0.5 * txt_sim, 4),
                "signals": signals,
                "explanation": explanations,
                "human_review_required": True,
            }
        return {
            "status": "NO_MATCH_FOUND",
            "matched_document_id": None,
            "score": round(fp_score, 4),
            "signals": signals,
            "explanation": ["Distinct invoice numbers detected; treated as separate transaction."],
            "human_review_required": False,
        }

    # Visual near-duplicate: strong pHash proximity AND not contradicted by total conflict
    if has_img and p_dist <= phash_max_dist and not fp_cmp["total_conflict"]:
        explanations.append(f"Image perceptual hash matches closely (pHash dist={p_dist} <= {phash_max_dist}, sim={vis_sim:.2f}).")
        if fp_cmp["invoice_number_match"]:
            explanations.append("Invoice number matches previously submitted evidence.")
        if txt_sim >= ocr_possible_sim:
            explanations.append(f"OCR text similarity is high ({txt_sim:.2f}).")
        return {
            "status": "VISUAL_NEAR_DUPLICATE",
            "matched_document_id": cand.document_id,
            "score": round(max(vis_sim, txt_sim), 4),
            "signals": signals,
            "explanation": explanations,
            "human_review_required": True,
        }

    # Content near-duplicate: strong structured fingerprint OR very high OCR text similarity (with no total conflict)
    if (fp_score >= 0.78 and not fp_cmp["total_conflict"]) or (txt_sim >= ocr_high_sim and not fp_cmp["total_conflict"]):
        if fp_cmp["invoice_number_match"]:
            explanations.append("Invoice number matches previously submitted evidence.")
        if fp_cmp["gstin_match"]:
            explanations.append("Supplier GSTIN matches.")
        if txt_sim >= ocr_high_sim:
            explanations.append(f"Extracted OCR text is substantially identical (sim={txt_sim:.2f}).")
        return {
            "status": "CONTENT_NEAR_DUPLICATE",
            "matched_document_id": cand.document_id,
            "score": round(max(fp_score, txt_sim), 4),
            "signals": signals,
            "explanation": explanations,
            "human_review_required": True,
        }

    # Possible duplicate: moderate OCR + visual or partial field signals
    if (txt_sim >= ocr_possible_sim and not fp_cmp["total_conflict"]) or (has_img and p_dist <= phash_max_dist + 4 and txt_sim >= 0.60):
        explanations.append(f"Moderate similarity detected (OCR sim={txt_sim:.2f}, pHash dist={p_dist}); human review suggested.")
        return {
            "status": "POSSIBLE_DUPLICATE",
            "matched_document_id": cand.document_id,
            "score": round(0.5 * vis_sim + 0.5 * txt_sim, 4),
            "signals": signals,
            "explanation": explanations,
            "human_review_required": True,
        }

    return {
        "status": "NO_MATCH_FOUND",
        "matched_document_id": None,
        "score": round(max(fp_score, txt_sim * 0.5), 4),
        "signals": signals,
        "explanation": ["No duplicate evidence signals above threshold."],
        "human_review_required": False,
    }
