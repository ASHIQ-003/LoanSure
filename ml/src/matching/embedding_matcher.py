"""Experiment C: Sentence-Transformer (all-MiniLM-L6-v2) Semantic Matcher."""

from typing import Any, Dict, List, Optional

import numpy as np

from ml.src.matching.plan_schema import ApprovedProjectPlan, PurchaseEvidence
from ml.src.matching.rule_matcher import check_restrictions
from ml.src.matching.text_normalizer import is_informative_text, normalize_for_matching


class EmbeddingMatcher:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", embedder=None):
        if embedder is not None:
            self.embedder = embedder
        else:
            from sentence_transformers import SentenceTransformer

            self.embedder = SentenceTransformer(model_name, device="cpu")
        self._cache: Dict[str, np.ndarray] = {}

    def _encode_cached(self, texts: List[str]) -> np.ndarray:
        missing = [t for t in texts if t not in self._cache]
        if missing:
            embs = self.embedder.encode(missing, batch_size=16, normalize_embeddings=True, show_progress_bar=False)
            for t, v in zip(missing, embs):
                self._cache[t] = v
        return np.vstack([self._cache[t] for t in texts])

    def match(
        self,
        plan: ApprovedProjectPlan,
        evidence: PurchaseEvidence,
        aligned_sim: float = 0.48,
        possibly_aligned_sim: float = 0.30,
        min_ocr_confidence: float = 0.65,
    ) -> Dict[str, Any]:
        if evidence.ocr_confidence is not None and float(evidence.ocr_confidence) < min_ocr_confidence:
            return {
                "status": "INSUFFICIENT_INFORMATION",
                "matched_expense_line": None,
                "score": 0.0,
                "signals": [f"Low OCR confidence ({evidence.ocr_confidence:.2f} < {min_ocr_confidence})."],
            }
        if not is_informative_text(evidence.description) or evidence.predicted_category == "unknown_unclear":
            return {
                "status": "INSUFFICIENT_INFORMATION",
                "matched_expense_line": None,
                "score": 0.0,
                "signals": ["Purchase description is missing, generic, or unknown_unclear."],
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

        line_texts = [
            normalize_for_matching(f"{li.description} ({plan.approved_activity})")
            for li in plan.approved_expense_lines
        ]
        p_vec = self._encode_cached([p_norm])
        l_vecs = self._encode_cached(line_texts)
        sims = (p_vec @ l_vecs.T)[0]

        best_idx = int(sims.argmax())
        best_sim = float(sims[best_idx])
        best_line = plan.approved_expense_lines[best_idx]

        if best_sim >= aligned_sim:
            status = "ALIGNED"
            sig = f"Semantic cosine similarity {best_sim:.3f} >= {aligned_sim} with {best_line.line_id} ('{best_line.description}')."
        elif best_sim >= possibly_aligned_sim:
            status = "POSSIBLY_ALIGNED"
            sig = f"Moderate semantic similarity {best_sim:.3f} with {best_line.line_id} ('{best_line.description}')."
        else:
            status = "NOT_MATCHED_TO_PROVIDED_PLAN"
            sig = f"Low semantic similarity ({best_sim:.3f} < {possibly_aligned_sim}) against approved expense lines."

        return {
            "status": status,
            "matched_expense_line": best_line.line_id if status != "NOT_MATCHED_TO_PROVIDED_PLAN" else None,
            "score": round(best_sim, 4),
            "signals": [sig],
        }
