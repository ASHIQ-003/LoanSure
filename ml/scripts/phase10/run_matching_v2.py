"""Phase 10: Matching V2 evaluation on harder unseen scenarios (tailoring, dairy, repair, incomplete)."""

import csv
import json
from pathlib import Path

from ml.src.matching.embedding_matcher import EmbeddingMatcher
from ml.src.matching.evaluate import compute_matching_metrics
from ml.src.matching.hybrid_matcher import HybridMatcher
from ml.src.matching.plan_schema import ApprovedProjectPlan, PurchaseEvidence
from ml.src.matching.rule_matcher import match_rule_based
from ml.src.matching.tfidf_matcher import match_tfidf

HARD_V2_SCENARIOS = [
    # Valid alternatives / synonyms
    ("Tailoring business", [{"line_id": "T1", "description": "Industrial sewing machines", "category": "machinery_equipment", "approved_amount": 50000}], "Single needle stitching unit 550W", 35000, "machinery_equipment", 0.90, 0.94, "ALIGNED"),
    ("Tailoring business", [{"line_id": "T2", "description": "Fabric and raw materials", "category": "raw_materials_inventory", "approved_amount": 30000}], "Polyester suiting cloth 80m", 14000, "raw_materials_inventory", 0.88, 0.92, "ALIGNED"),
    ("Dairy business", [{"line_id": "D1", "description": "Milking machine and milk cream separator", "category": "machinery_equipment", "approved_amount": 60000}], "Stainless steel milk chiller 200L", 42000, "machinery_equipment", 0.85, 0.93, "POSSIBLY_ALIGNED"),
    ("Dairy business", [{"line_id": "D2", "description": "Cattle feed pellets and dry fodder", "category": "raw_materials_inventory", "approved_amount": 40000}], "Green maize silage fodder bales", 8000, "raw_materials_inventory", 0.89, 0.91, "ALIGNED"),
    # Cross-business false-alignment traps
    ("Tailoring business", [{"line_id": "T1", "description": "Industrial sewing machines", "category": "machinery_equipment", "approved_amount": 50000}], "Automatic milking machine single bucket", 35000, "machinery_equipment", 0.94, 0.95, "NOT_MATCHED_TO_PROVIDED_PLAN"),
    ("Small grocery store", [{"line_id": "G1", "description": "Grocery grains pulses and oil stock", "category": "raw_materials_inventory", "approved_amount": 70000}], "Cotton fabric rolls 100m", 18000, "raw_materials_inventory", 0.92, 0.94, "NOT_MATCHED_TO_PROVIDED_PLAN"),
    ("Repair workshop", [{"line_id": "R1", "description": "Air compressor and welding machine", "category": "machinery_equipment", "approved_amount": 70000}], "Commercial dough kneader 15kg", 28000, "machinery_equipment", 0.91, 0.95, "NOT_MATCHED_TO_PROVIDED_PLAN"),
    # Ambiguous / incomplete / low-OCR
    ("Tailoring business", [], "Industrial sewing machine 550W", 40000, "machinery_equipment", 0.91, 0.94, "INSUFFICIENT_INFORMATION"),
    ("Poultry business", [{"line_id": "P1", "description": "Poultry incubator", "category": "machinery_equipment", "approved_amount": 50000}], "Assorted hardware material", 3500, "unknown_unclear", 0.30, 0.90, "INSUFFICIENT_INFORMATION"),
    ("Small food business", [{"line_id": "F1", "description": "Commercial gas stove", "category": "machinery_equipment", "approved_amount": 40000}], "Commercial 2-burner gas stove range", 16000, "machinery_equipment", 0.91, 0.40, "INSUFFICIENT_INFORMATION"),
    # Operational supporting expenses
    ("Repair workshop", [{"line_id": "R1", "description": "Air compressor and welding machine", "category": "machinery_equipment", "approved_amount": 70000}], "Shop electrical wiring repair", 2500, "repairs_maintenance", 0.88, 0.92, "POSSIBLY_ALIGNED"),
    ("Small food business", [{"line_id": "F1", "description": "Commercial gas stove", "category": "machinery_equipment", "approved_amount": 40000}], "Commercial LPG cylinder refill 19kg", 2100, "rent_utilities", 0.89, 0.93, "POSSIBLY_ALIGNED"),
]


def main():
    emb = EmbeddingMatcher()
    hyb = HybridMatcher(embedding_matcher=emb)
    y_true = [s[7] for s in HARD_V2_SCENARIOS]

    p_rule, p_tf, p_emb, p_hyb = [], [], [], []
    for act, lines, desc, amt, cat, cls_c, ocr_c, _ in HARD_V2_SCENARIOS:
        plan = ApprovedProjectPlan.from_dict({"loan_id": "V2-HARD", "approved_activity": act, "approved_expense_lines": lines})
        ev = PurchaseEvidence(document_id="D", line_item_id="I", description=desc, amount=amt, predicted_category=cat, classification_confidence=cls_c, ocr_confidence=ocr_c)
        p_rule.append(match_rule_based(plan, ev)["status"])
        p_tf.append(match_tfidf(plan, ev, aligned_sim=0.25, possibly_aligned_sim=0.10)["status"])
        p_emb.append(emb.match(plan, ev, aligned_sim=0.55, possibly_aligned_sim=0.35)["status"])
        p_hyb.append(hyb.match(plan, ev, aligned_sim=0.42, possibly_aligned_sim=0.26)["status"])

    rows = [
        {"model": "Rule-Based Baseline", **{k: v for k, v in compute_matching_metrics(y_true, p_rule).items() if k in {"macro_f1", "aligned_precision", "false_alignment_rate", "abstain_coverage", "selective_accuracy"}}},
        {"model": "TF-IDF Cosine", **{k: v for k, v in compute_matching_metrics(y_true, p_tf).items() if k in {"macro_f1", "aligned_precision", "false_alignment_rate", "abstain_coverage", "selective_accuracy"}}},
        {"model": "SentenceTransformer (MiniLM)", **{k: v for k, v in compute_matching_metrics(y_true, p_emb).items() if k in {"macro_f1", "aligned_precision", "false_alignment_rate", "abstain_coverage", "selective_accuracy"}}},
        {"model": "Hybrid Matcher", **{k: v for k, v in compute_matching_metrics(y_true, p_hyb).items() if k in {"macro_f1", "aligned_precision", "false_alignment_rate", "abstain_coverage", "selective_accuracy"}}},
    ]
    Path("ml/reports/phase10").mkdir(parents=True, exist_ok=True)
    with open("ml/reports/phase10/matching_v2_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
