"""Validation-only threshold tuning for Phase 5 matching (prioritizes low false-alignment)."""

from typing import Any, Callable, Dict, List, Tuple

from sklearn.metrics import f1_score


def tune_thresholds_on_val(
    eval_fn: Callable[[float, float], List[str]],
    y_val: List[str],
    aligned_grid: List[float],
    possibly_grid: List[float],
) -> Tuple[float, float, Dict[str, float]]:
    """
    Grid search (aligned_sim, possibly_aligned_sim) on validation split ONLY.
    Penalizes false ALIGNED predictions heavily.
    """
    best_obj = -1.0
    best_a = aligned_grid[0]
    best_p = possibly_grid[0]
    best_stats: Dict[str, float] = {}

    for a_th in aligned_grid:
        for p_th in possibly_grid:
            if p_th >= a_th:
                continue
            preds = eval_fn(a_th, p_th)
            macro_f1 = float(f1_score(y_val, preds, average="macro", zero_division=0))
            aligned_preds = [yt for yp, yt in zip(preds, y_val) if yp == "ALIGNED"]
            aligned_prec = sum(1 for yt in aligned_preds if yt == "ALIGNED") / len(aligned_preds) if aligned_preds else 0.0
            false_align_rate = 1.0 - aligned_prec if aligned_preds else 0.0
            # Objective: Macro F1 minus 0.5 * false_alignment_rate
            obj = macro_f1 - 0.5 * false_align_rate
            if obj > best_obj:
                best_obj = obj
                best_a = a_th
                best_p = p_th
                best_stats = {
                    "val_macro_f1": round(macro_f1, 4),
                    "val_aligned_precision": round(aligned_prec, 4),
                    "val_false_alignment_rate": round(false_align_rate, 4),
                }

    return best_a, best_p, best_stats
