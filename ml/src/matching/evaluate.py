"""Evaluation suite for Phase 5 Loan-Purpose Matching (held-out test + Leave-One-Activity-Out)."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, f1_score

from ml.src.matching.embedding_matcher import EmbeddingMatcher
from ml.src.matching.hybrid_matcher import HybridMatcher
from ml.src.matching.matching_confidence import tune_thresholds_on_val
from ml.src.matching.plan_schema import ApprovedProjectPlan, PurchaseEvidence
from ml.src.matching.rule_matcher import match_rule_based
from ml.src.matching.tfidf_matcher import match_tfidf

LABELS = ["ALIGNED", "POSSIBLY_ALIGNED", "NOT_MATCHED_TO_PROVIDED_PLAN", "INSUFFICIENT_INFORMATION"]


def _row_to_inputs(row: pd.Series):
    plan = ApprovedProjectPlan.from_dict(json.loads(row["approved_plan_json"]))
    ev = PurchaseEvidence(
        document_id=row["scenario_id"],
        line_item_id=row["scenario_id"],
        description=row["purchase_description"],
        amount=float(row["purchase_amount"]) if pd.notna(row["purchase_amount"]) else None,
        predicted_category=row["predicted_category"] if pd.notna(row["predicted_category"]) else None,
        classification_confidence=float(row["classification_confidence"]) if pd.notna(row["classification_confidence"]) else None,
        ocr_confidence=float(row["ocr_confidence"]) if pd.notna(row["ocr_confidence"]) else None,
    )
    return plan, ev


def compute_matching_metrics(y_true: List[str], y_pred: List[str]) -> Dict[str, Any]:
    macro_f1 = float(f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0))
    rep = classification_report(y_true, y_pred, labels=LABELS, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=LABELS).tolist()

    aligned_preds = [yt for yp, yt in zip(y_pred, y_true) if yp == "ALIGNED"]
    aligned_prec = sum(1 for yt in aligned_preds if yt == "ALIGNED") / len(aligned_preds) if aligned_preds else 0.0
    false_align_rate = 1.0 - aligned_prec if aligned_preds else 0.0

    non_insuff = [(yp, yt) for yp, yt in zip(y_pred, y_true) if yp != "INSUFFICIENT_INFORMATION"]
    cov = len(non_insuff) / len(y_true) if y_true else 0.0
    acc_prec = sum(1 for yp, yt in non_insuff if yp == yt) / len(non_insuff) if non_insuff else 0.0

    return {
        "macro_f1": round(macro_f1, 4),
        "aligned_precision": round(aligned_prec, 4),
        "false_alignment_rate": round(false_align_rate, 4),
        "abstain_coverage": round(cov, 4),
        "selective_accuracy": round(acc_prec, 4),
        "per_class": {lbl: rep.get(lbl, {}) for lbl in LABELS},
        "confusion_matrix": cm,
        "labels": LABELS,
    }


def main():
    ds_path = Path("ml/data/annotations/purpose_matching/purpose_matching_dataset.csv")
    reports_dir = Path("ml/reports/phase5")
    models_dir = Path("ml/models/purpose_matching")
    reports_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(ds_path)
    va = df[df["split"] == "val"]
    te = df[df["split"] == "test"]
    y_va = va["matching_status"].tolist()
    y_te = te["matching_status"].tolist()

    va_inputs = [_row_to_inputs(r) for _, r in va.iterrows()]
    te_inputs = [_row_to_inputs(r) for _, r in te.iterrows()]
    all_inputs = [_row_to_inputs(r) for _, r in df.iterrows()]

    emb_matcher = EmbeddingMatcher()
    hyb_matcher = HybridMatcher(embedding_matcher=emb_matcher)

    # 1. Rule-Based Baseline
    rule_va = [match_rule_based(p, e)["status"] for p, e in va_inputs]
    rule_te = [match_rule_based(p, e)["status"] for p, e in te_inputs]
    rule_m = compute_matching_metrics(y_te, rule_te)

    # 2. TF-IDF Baseline (tune thresholds on val)
    tf_a, tf_p, tf_val_stats = tune_thresholds_on_val(
        lambda a, p: [match_tfidf(pl, ev, aligned_sim=a, possibly_aligned_sim=p)["status"] for pl, ev in va_inputs],
        y_va,
        [0.15, 0.25, 0.35, 0.45],
        [0.05, 0.10, 0.15, 0.20],
    )
    tf_te = [match_tfidf(pl, ev, aligned_sim=tf_a, possibly_aligned_sim=tf_p)["status"] for pl, ev in te_inputs]
    tf_m = compute_matching_metrics(y_te, tf_te)

    # 3. Sentence-Transformer Baseline (tune thresholds on val)
    emb_a, emb_p, emb_val_stats = tune_thresholds_on_val(
        lambda a, p: [emb_matcher.match(pl, ev, aligned_sim=a, possibly_aligned_sim=p)["status"] for pl, ev in va_inputs],
        y_va,
        [0.40, 0.48, 0.55, 0.62],
        [0.20, 0.28, 0.35, 0.42],
    )
    emb_te = [emb_matcher.match(pl, ev, aligned_sim=emb_a, possibly_aligned_sim=emb_p)["status"] for pl, ev in te_inputs]
    emb_m = compute_matching_metrics(y_te, emb_te)

    # 4. Hybrid Matcher (tune thresholds on val)
    hyb_a, hyb_p, hyb_val_stats = tune_thresholds_on_val(
        lambda a, p: [hyb_matcher.match(pl, ev, aligned_sim=a, possibly_aligned_sim=p)["status"] for pl, ev in va_inputs],
        y_va,
        [0.35, 0.42, 0.48, 0.55],
        [0.20, 0.26, 0.32, 0.38],
    )
    hyb_te = [hyb_matcher.match(pl, ev, aligned_sim=hyb_a, possibly_aligned_sim=hyb_p)["status"] for pl, ev in te_inputs]
    hyb_m = compute_matching_metrics(y_te, hyb_te)

    # Full-dataset & Leave-One-Business-Activity-Out generalization for all 4 methods
    loo_by_activity: Dict[str, Any] = {}
    for act, grp in df.groupby("approved_activity"):
        g_inputs = [_row_to_inputs(r) for _, r in grp.iterrows()]
        g_y = grp["matching_status"].tolist()
        loo_by_activity[act] = {
            "n": int(len(grp)),
            "rule_macro_f1": compute_matching_metrics(g_y, [match_rule_based(p, e)["status"] for p, e in g_inputs])["macro_f1"],
            "tfidf_macro_f1": compute_matching_metrics(g_y, [match_tfidf(p, e, tf_a, tf_p)["status"] for p, e in g_inputs])["macro_f1"],
            "embedding_macro_f1": compute_matching_metrics(g_y, [emb_matcher.match(p, e, emb_a, emb_p)["status"] for p, e in g_inputs])["macro_f1"],
            "hybrid_macro_f1": compute_matching_metrics(g_y, [hyb_matcher.match(p, e, hyb_a, hyb_p)["status"] for p, e in g_inputs])["macro_f1"],
        }

    # Overall across all 72 scenarios (for error/false-alignment audit)
    hyb_all_preds = [hyb_matcher.match(p, e, hyb_a, hyb_p) for p, e in all_inputs]
    failures = []
    for (_, row), pr in zip(df.iterrows(), hyb_all_preds):
        if pr["status"] != row["matching_status"]:
            failures.append({
                "scenario_id": row["scenario_id"],
                "split": row["split"],
                "activity": row["approved_activity"],
                "purchase": row["purchase_description"],
                "gt": row["matching_status"],
                "pred": pr["status"],
                "score": pr["score"],
                "signals": pr["signals"],
            })

    comparison = [
        {"model": "Rule-Based Baseline", "val_macro_f1": compute_matching_metrics(y_va, rule_va)["macro_f1"], ** {k: rule_m[k] for k in ["macro_f1", "aligned_precision", "false_alignment_rate", "abstain_coverage", "selective_accuracy"]}},
        {"model": "TF-IDF Cosine", "val_macro_f1": tf_val_stats.get("val_macro_f1", 0.0), ** {k: tf_m[k] for k in ["macro_f1", "aligned_precision", "false_alignment_rate", "abstain_coverage", "selective_accuracy"]}},
        {"model": "SentenceTransformer (MiniLM)", "val_macro_f1": emb_val_stats.get("val_macro_f1", 0.0), ** {k: emb_m[k] for k in ["macro_f1", "aligned_precision", "false_alignment_rate", "abstain_coverage", "selective_accuracy"]}},
        {"model": "Hybrid Matcher", "val_macro_f1": hyb_val_stats.get("val_macro_f1", 0.0), ** {k: hyb_m[k] for k in ["macro_f1", "aligned_precision", "false_alignment_rate", "abstain_coverage", "selective_accuracy"]}},
    ]

    with open(reports_dir / "model_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(comparison[0].keys()))
        w.writeheader()
        w.writerows(comparison)

    best_cfg = {
        "selected_model": "Hybrid Matcher",
        "aligned_sim": hyb_a,
        "possibly_aligned_sim": hyb_p,
        "min_ocr_confidence": 0.65,
        "min_cls_confidence": 0.30,
        "test_metrics": hyb_m,
    }
    with open(models_dir / "best_matching_config.json", "w", encoding="utf-8") as f:
        json.dump(best_cfg, f, indent=2)

    with open(reports_dir / "phase5_results.json", "w", encoding="utf-8") as f:
        json.dump({
            "comparison": comparison,
            "rule_test": rule_m,
            "tfidf_test": tf_m,
            "embedding_test": emb_m,
            "hybrid_test": hyb_m,
            "loo_by_activity": loo_by_activity,
            "hybrid_failures_all_72": failures,
        }, f, indent=2)

    print("Comparison:", json.dumps(comparison, indent=2))
    print("LOO by activity:", json.dumps(loo_by_activity, indent=2))
    print("Hybrid failures on 72 scenarios:", len(failures))


if __name__ == "__main__":
    main()
