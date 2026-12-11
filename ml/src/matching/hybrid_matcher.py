"""Experiment D: Hybrid Loan-Purpose Matcher combining rules, Phase 4 category, and semantic similarity."""

from typing import Any, Dict, List, Optional

from rapidfuzz import fuzz

from ml.src.matching.embedding_matcher import EmbeddingMatcher
from ml.src.matching.plan_schema import ApprovedExpenseLine, ApprovedProjectPlan, PurchaseEvidence
from ml.src.matching.rule_matcher import RELATED_SUPPORTING_CATEGORIES, check_restrictions
from ml.src.matching.text_normalizer import expand_synonyms, is_informative_text, normalize_for_matching


class HybridMatcher:
    def __init__(self, embedding_matcher: Optional[EmbeddingMatcher] = None):
        self.emb_matcher = embedding_matcher or EmbeddingMatcher()

    def match(
        self,
        plan: ApprovedProjectPlan,
        evidence: PurchaseEvidence,
        aligned_sim: float = 0.45,
        possibly_aligned_sim: float = 0.28,
        min_ocr_confidence: float = 0.65,
        min_cls_confidence: float = 0.30,
    ) -> Dict[str, Any]:
        signals: List[str] = []

        # 1. OCR & text sufficiency gates
        if evidence.ocr_confidence is not None and float(evidence.ocr_confidence) < min_ocr_confidence:
            return {
                "status": "INSUFFICIENT_INFORMATION",
                "matched_expense_line": None,
                "score": 0.0,
                "signals": [f"Low OCR confidence ({evidence.ocr_confidence:.2f} < {min_ocr_confidence}); human verification required."],
            }

        if not is_informative_text(evidence.description):
            return {
                "status": "INSUFFICIENT_INFORMATION",
                "matched_expense_line": None,
                "score": 0.0,
                "signals": ["Purchase description is generic or missing."],
            }

        if not plan.approved_expense_lines:
            return {
                "status": "INSUFFICIENT_INFORMATION",
                "matched_expense_line": None,
                "score": 0.0,
                "signals": ["Approved project plan contains no explicit expense lines."],
            }

        # 2. Explicit plan restrictions gate (runs even if Phase 4 classifier abstained)
        p_norm = normalize_for_matching(evidence.description)
        restr_msg = check_restrictions(p_norm, plan.approved_expense_lines)
        if restr_msg:
            return {
                "status": "NOT_MATCHED_TO_PROVIDED_PLAN",
                "matched_expense_line": None,
                "score": 0.0,
                "signals": [restr_msg],
            }

        if evidence.predicted_category == "unknown_unclear":
            return {
                "status": "INSUFFICIENT_INFORMATION",
                "matched_expense_line": None,
                "score": 0.0,
                "signals": ["Purchase description classified as unknown_unclear."],
            }

        # 3. Compute semantic similarities against each approved expense line
        line_texts = [
            normalize_for_matching(f"{li.description} ({plan.approved_activity})")
            for li in plan.approved_expense_lines
        ]
        p_vec = self.emb_matcher._encode_cached([p_norm])
        l_vecs = self.emb_matcher._encode_cached(line_texts)
        sims = (p_vec @ l_vecs.T)[0]

        # Also compute semantic similarity against approved activity itself
        act_norm = normalize_for_matching(plan.approved_activity)
        act_sim = float((p_vec @ self.emb_matcher._encode_cached([act_norm]).T)[0][0]) if act_norm else 0.0

        p_expanded = expand_synonyms(p_norm)
        best_idx = 0
        best_hybrid = -1.0
        best_sim = 0.0
        best_cat_match = False
        best_syn_hit = False

        for idx, line in enumerate(plan.approved_expense_lines):
            sem_sim = float(sims[idx])
            l_norm = normalize_for_matching(line.description)
            l_expanded = expand_synonyms(l_norm)
            syn_hit = any(t in l_norm for t in p_expanded if len(t) > 3) or any(t in p_norm for t in l_expanded if len(t) > 3)
            fuzzy = fuzz.token_set_ratio(p_norm, l_norm) / 100.0
            cat_match = bool(
                evidence.predicted_category
                and evidence.predicted_category == line.category
                and (evidence.classification_confidence is None or evidence.classification_confidence >= min_cls_confidence)
            )
            hybrid_score = sem_sim + (0.18 if cat_match else 0.0) + (0.12 if syn_hit else 0.0) + (0.10 * fuzzy)
            if hybrid_score > best_hybrid:
                best_hybrid = hybrid_score
                best_idx = idx
                best_sim = sem_sim
                best_cat_match = cat_match
                best_syn_hit = syn_hit

        best_line = plan.approved_expense_lines[best_idx]

        # 4. Conservative decision rules prioritizing low false-alignment rate:
        # ALIGNED requires strong semantic/synonym support AND category agreement (or very high semantic match >= 0.58)
        if (best_cat_match and (best_sim >= aligned_sim or best_syn_hit)) or (best_sim >= max(0.58, aligned_sim + 0.12)):
            if best_cat_match:
                signals.append(f"Purchase category '{evidence.predicted_category}' matches approved line {best_line.line_id}.")
            if best_syn_hit:
                signals.append(f"Direct keyword/synonym match with '{best_line.description}'.")
            signals.append(f"Semantic similarity {best_sim:.3f} with '{best_line.description}' (hybrid={best_hybrid:.3f}).")
            return {
                "status": "ALIGNED",
                "matched_expense_line": best_line.line_id,
                "score": round(min(1.0, best_hybrid), 4),
                "signals": signals,
            }

        # POSSIBLY_ALIGNED: moderate semantic match, or operational supporting category related to activity
        if best_sim >= possibly_aligned_sim or (
            evidence.predicted_category in RELATED_SUPPORTING_CATEGORIES and act_sim >= 0.18
        ):
            signals.append(f"Plausible relationship to {best_line.line_id} ('{best_line.description}', sem_sim={best_sim:.3f}, act_sim={act_sim:.3f}).")
            if not best_cat_match:
                signals.append(f"Purchase category '{evidence.predicted_category}' is not explicitly listed in plan; human review required.")
            return {
                "status": "POSSIBLY_ALIGNED",
                "matched_expense_line": best_line.line_id if best_sim >= possibly_aligned_sim else None,
                "score": round(min(1.0, best_hybrid), 4),
                "signals": signals,
            }

        return {
            "status": "NOT_MATCHED_TO_PROVIDED_PLAN",
            "matched_expense_line": None,
            "score": round(max(0.0, best_sim), 4),
            "signals": [f"Low semantic support (max sem_sim={best_sim:.3f}) and no category/synonym match in supplied plan."],
        }
