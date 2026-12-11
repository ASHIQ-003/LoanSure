"""Confidence calibration and abstention logic for LoanTrack Phase 4."""

from typing import Any, Dict, List, Tuple

import numpy as np


def apply_abstention(
    probs: np.ndarray,
    classes: List[str],
    unknown_label: str = "unknown_unclear",
    min_confidence: float = 0.35,
    min_margin: float = 0.08,
) -> List[Dict[str, Any]]:
    """
    Convert class probability vectors into structured predictions with abstention.
    Abstains (predicts unknown_label, abstained=True) when:
      - top probability < min_confidence, OR
      - (top1 - top2) < min_margin (ambiguous between two classes)
    """
    results: List[Dict[str, Any]] = []
    for row in probs:
        order = np.argsort(-row)
        top1_idx = int(order[0])
        top2_idx = int(order[1]) if len(order) > 1 else top1_idx
        p1 = float(row[top1_idx])
        p2 = float(row[top2_idx])
        c1 = classes[top1_idx]
        c2 = classes[top2_idx]

        abstained = False
        pred = c1
        if c1 == unknown_label:
            abstained = True
        elif p1 < min_confidence or (p1 - p2) < min_margin:
            abstained = True
            pred = unknown_label

        alternatives = [
            {"category": classes[int(i)], "confidence": round(float(row[int(i)]), 4)}
            for i in order[1:3]
        ]

        results.append({
            "predicted_category": pred,
            "raw_top_category": c1,
            "confidence": round(p1, 4),
            "margin": round(p1 - p2, 4),
            "alternatives": alternatives,
            "abstained": abstained,
        })
    return results


def tune_abstention_threshold(
    val_probs: np.ndarray,
    val_y: List[str],
    classes: List[str],
    unknown_label: str = "unknown_unclear",
) -> Tuple[float, float, Dict[str, float]]:
    """Grid search min_confidence and min_margin on validation data for best F1 with high precision."""
    best_score = -1.0
    best_conf = 0.30
    best_margin = 0.05
    best_stats: Dict[str, float] = {}

    for conf_th in [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]:
        for marg_th in [0.00, 0.03, 0.05, 0.08, 0.10]:
            preds = apply_abstention(val_probs, classes, unknown_label, conf_th, marg_th)
            non_abs = [(p["predicted_category"], y) for p, y in zip(preds, val_y) if not p["abstained"]]
            if not non_abs:
                continue
            cov = len(non_abs) / len(val_y)
            prec = sum(1 for p, y in non_abs if p == y) / len(non_abs)
            # Balance precision and coverage (harmonic-like score prioritizing precision)
            score = (1.5 * prec * cov) / (0.5 * prec + cov) if (prec + cov) > 0 else 0.0
            if score > best_score and cov >= 0.65:
                best_score = score
                best_conf = conf_th
                best_margin = marg_th
                best_stats = {"val_non_abstain_precision": round(prec, 4), "val_coverage": round(cov, 4)}

    return best_conf, best_margin, best_stats
