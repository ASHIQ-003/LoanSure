"""Experiment A: Deterministic Rule-Based Baseline for Loan-Purpose Matching."""

import re
from typing import Any, Dict, List, Optional, Tuple

from ml.src.matching.plan_schema import ApprovedExpenseLine, ApprovedProjectPlan, PurchaseEvidence
from ml.src.matching.text_normalizer import expand_synonyms, is_informative_text, normalize_for_matching

RESTRICTION_TERMS = {
    "no domestic consumer electronics": {"television", "tv", "smart tv", "gaming", "ps5", "home theater"},
    "no alcohol or tobacco": {"beer", "liquor", "whisky", "wine", "alcohol", "cigarette", "tobacco"},
}

RELATED_SUPPORTING_CATEGORIES = {"repairs_maintenance", "transportation_logistics", "marketing_services", "rent_utilities", "other_approved_expenses"}


def check_restrictions(purchase_norm: str, lines: List[ApprovedExpenseLine]) -> Optional[str]:
    for line in lines:
        for restr in line.restrictions:
            r_low = restr.lower().strip()
            banned = RESTRICTION_TERMS.get(r_low, set())
            if any(b in purchase_norm for b in banned):
                return f"Triggered explicit plan restriction '{restr}' on {line.line_id}"
            # Also check simple "no X" pattern
            m = re.match(r"no\s+(.+)", r_low)
            if m and m.group(1) in purchase_norm:
                return f"Triggered explicit plan restriction '{restr}' on {line.line_id}"
    return None


def match_rule_based(
    plan: ApprovedProjectPlan,
    evidence: PurchaseEvidence,
    min_ocr_confidence: float = 0.65,
) -> Dict[str, Any]:
    signals: List[str] = []

    if evidence.ocr_confidence is not None and float(evidence.ocr_confidence) < min_ocr_confidence:
        return {
            "status": "INSUFFICIENT_INFORMATION",
            "matched_expense_line": None,
            "score": 0.0,
            "signals": [f"Low OCR confidence ({evidence.ocr_confidence:.2f} < {min_ocr_confidence}); cannot reliably verify purchase."],
        }

    if not is_informative_text(evidence.description) or evidence.predicted_category == "unknown_unclear":
        return {
            "status": "INSUFFICIENT_INFORMATION",
            "matched_expense_line": None,
            "score": 0.0,
            "signals": ["Purchase description is missing, generic, or classified as unknown_unclear."],
        }

    if not plan.approved_expense_lines:
        return {
            "status": "INSUFFICIENT_INFORMATION",
            "matched_expense_line": None,
            "score": 0.0,
            "signals": ["Approved project plan contains no explicit expense lines."],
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

    p_tokens = set(p_norm.split())
    p_expanded = expand_synonyms(p_norm)

    best_line: Optional[ApprovedExpenseLine] = None
    best_overlap = 0.0
    best_cat_match = False

    for line in plan.approved_expense_lines:
        l_norm = normalize_for_matching(line.description)
        l_tokens = set(l_norm.split())
        l_expanded = expand_synonyms(l_norm)

        tok_overlap = len(p_tokens & l_tokens) / max(1, len(p_tokens | l_tokens))
        syn_hit = any(term in l_norm for term in p_expanded if len(term) > 3) or any(term in p_norm for term in l_expanded if len(term) > 3)
        cat_match = bool(evidence.predicted_category and evidence.predicted_category == line.category)

        score = tok_overlap + (0.35 if syn_hit else 0.0) + (0.30 if cat_match else 0.0)
        if score > best_overlap:
            best_overlap = score
            best_line = line
            best_cat_match = cat_match

    if best_line and best_cat_match and best_overlap >= 0.40:
        signals.append(f"Category '{evidence.predicted_category}' matches approved line {best_line.line_id}.")
        signals.append(f"Keyword/synonym overlap with '{best_line.description}' (rule_score={best_overlap:.2f}).")
        return {
            "status": "ALIGNED",
            "matched_expense_line": best_line.line_id,
            "score": round(min(1.0, best_overlap), 4),
            "signals": signals,
        }

    if best_line and (best_cat_match or best_overlap >= 0.25):
        signals.append(f"Partial rule overlap with {best_line.line_id} ('{best_line.description}', rule_score={best_overlap:.2f}).")
        return {
            "status": "POSSIBLY_ALIGNED",
            "matched_expense_line": best_line.line_id,
            "score": round(min(1.0, best_overlap), 4),
            "signals": signals,
        }

    if evidence.predicted_category in RELATED_SUPPORTING_CATEGORIES:
        signals.append(f"Supporting operational category '{evidence.predicted_category}' not explicitly listed in plan; requires human review.")
        return {
            "status": "POSSIBLY_ALIGNED",
            "matched_expense_line": None,
            "score": 0.30,
            "signals": signals,
        }

    return {
        "status": "NOT_MATCHED_TO_PROVIDED_PLAN",
        "matched_expense_line": None,
        "score": round(best_overlap, 4),
        "signals": ["No category or keyword support found in the supplied approved expense lines."],
    }
