"""API-ready Loan-Purpose Matching inference combining HybridMatcher + BudgetValidator."""

import json
from pathlib import Path
from typing import Any, Dict, Optional

from ml.src.matching.budget_validator import validate_budget
from ml.src.matching.hybrid_matcher import HybridMatcher
from ml.src.matching.plan_schema import ApprovedProjectPlan, PurchaseEvidence, PurposeMatchResult


class LoanPurposeMatcher:
    def __init__(self, config_path: str = "ml/models/purpose_matching/best_matching_config.json"):
        p = Path(config_path)
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            self.aligned_sim = float(cfg.get("aligned_sim", 0.42))
            self.possibly_aligned_sim = float(cfg.get("possibly_aligned_sim", 0.26))
            self.min_ocr_conf = float(cfg.get("min_ocr_confidence", 0.65))
            self.min_cls_conf = float(cfg.get("min_cls_confidence", 0.30))
        else:
            self.aligned_sim = 0.42
            self.possibly_aligned_sim = 0.26
            self.min_ocr_conf = 0.65
            self.min_cls_conf = 0.30
        self.matcher = HybridMatcher()

    def assess_purchase(self, plan_dict: Dict[str, Any], evidence_dict: Dict[str, Any]) -> Dict[str, Any]:
        plan = ApprovedProjectPlan.from_dict(plan_dict)
        evidence = PurchaseEvidence.from_dict(evidence_dict)

        match_res = self.matcher.match(
            plan=plan,
            evidence=evidence,
            aligned_sim=self.aligned_sim,
            possibly_aligned_sim=self.possibly_aligned_sim,
            min_ocr_confidence=self.min_ocr_conf,
            min_cls_confidence=self.min_cls_conf,
        )

        matched_line = next(
            (li for li in plan.approved_expense_lines if li.line_id == match_res["matched_expense_line"]),
            None,
        )
        budget_res = validate_budget(plan, evidence, matched_line)

        signals = list(match_res["signals"])
        signals.extend(budget_res.get("warnings", []))
        if budget_res["status"] in ("WITHIN_LINE_BUDGET", "WITHIN_OVERALL_BUDGET"):
            signals.append(f"Purchase amount is within remaining approved budget ({budget_res['scope']}).")

        human_review = bool(
            match_res["status"] != "ALIGNED"
            or budget_res["status"] in ("EXCEEDS_LINE_BUDGET", "EXCEEDS_OVERALL_BUDGET", "AMOUNT_MISSING")
            or evidence.duplicate_status not in ("NO_MATCH_FOUND", "ORIGINAL", "")
            or (evidence.ocr_confidence is not None and float(evidence.ocr_confidence) < 0.80)
        )

        out = PurposeMatchResult(
            status=match_res["status"],
            matched_expense_line=match_res["matched_expense_line"],
            purchase_description=evidence.description,
            matching_signals=signals,
            confidence_score=match_res["score"],
            budget_validation=budget_res,
            human_review_required=human_review,
            source_evidence={
                "document_id": evidence.document_id,
                "line_item_id": evidence.line_item_id,
                "predicted_category": evidence.predicted_category,
                "classification_confidence": evidence.classification_confidence,
                "ocr_confidence": evidence.ocr_confidence,
            },
        )
        return out.to_dict()
