"""Experiment B: TF-IDF Cosine Similarity Baseline for Loan-Purpose Matching."""

from typing import Any, Dict, List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ml.src.matching.plan_schema import ApprovedProjectPlan, PurchaseEvidence
from ml.src.matching.rule_matcher import check_restrictions
from ml.src.matching.text_normalizer import is_informative_text, normalize_for_matching


def match_tfidf(
    plan: ApprovedProjectPlan,
    evidence: PurchaseEvidence,
    aligned_sim: float = 0.25,
    possibly_aligned_sim: float = 0.10,
    min_ocr_confidence: float = 0.65,
) -> Dict[str, Any]:
    if evidence.ocr_confidence is not None and float(evidence.ocr_confidence) < min_ocr_confidence:
        return {
            "status": "INSUFFICIENT_INFORMATION",
            "matched_expense_line": None,
            "score": 0.0,
            "signals": [f"Low OCR confidence ({evidence.ocr_confidence:.2f} < {min_ocr_confidence})."],
        }
    if not is_informative_text(evidence.description):
        return {
            "status": "INSUFFICIENT_INFORMATION",
            "matched_expense_line": None,
            "score": 0.0,
            "signals": ["Uninformative or missing purchase description."],
        }
    if not plan.approved_expense_lines:
        return {
            "status": "INSUFFICIENT_INFORMATION",
            "matched_expense_line": None,
            "score": 0.0,
            "signals": ["Approved project plan contains no expense lines."],
        }

    p_norm = normalize_for_matching(evidence.description)
    restr_msg = check_restrictions(p_norm, plan.approved_expense_lines)
    if restr_msg:
        return {
            "status": "NOT_MATCHED_TO_PROVIDED_PLAN",
            "matched_expense_line": None,
            "score": 0.0,
            "signals": [restr_msg],
        }

    line_texts = [normalize_for_matching(f"{li.description} {li.category.replace('_', ' ')}") for li in plan.approved_expense_lines]
    corpus = [p_norm] + line_texts
    vec = TfidfVectorizer(ngram_range=(1, 2), analyzer="word")
    mat = vec.fit_transform(corpus)
    sims = cosine_similarity(mat[0:1], mat[1:])[0]

    best_idx = int(sims.argmax())
    best_sim = float(sims[best_idx])
    best_line = plan.approved_expense_lines[best_idx]

    if best_sim >= aligned_sim:
        status = "ALIGNED"
        sig = f"TF-IDF cosine similarity {best_sim:.3f} >= {aligned_sim} with {best_line.line_id} ('{best_line.description}')."
    elif best_sim >= possibly_aligned_sim:
        status = "POSSIBLY_ALIGNED"
        sig = f"Moderate TF-IDF similarity {best_sim:.3f} with {best_line.line_id} ('{best_line.description}')."
    else:
        status = "NOT_MATCHED_TO_PROVIDED_PLAN"
        sig = f"Low TF-IDF similarity ({best_sim:.3f} < {possibly_aligned_sim}) against all approved lines."

    return {
        "status": status,
        "matched_expense_line": best_line.line_id if status != "NOT_MATCHED_TO_PROVIDED_PLAN" else None,
        "score": round(best_sim, 4),
        "signals": [sig],
    }
