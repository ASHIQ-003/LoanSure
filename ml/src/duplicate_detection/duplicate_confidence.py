"""Validation-only threshold tuning for Phase 6 duplicate detection."""

from typing import Callable, Dict, List, Tuple

from sklearn.metrics import f1_score


def tune_duplicate_thresholds(
    eval_fn: Callable[[int, float], List[int]],
    y_val_bin: List[int],
    phash_grid: List[int],
    ocr_grid: List[float],
) -> Tuple[int, float, Dict[str, float]]:
    """
    Tune (phash_max_dist, ocr_high_sim) on validation pairs ONLY.
    Penalizes false positives heavily to avoid flagging legitimate separate invoices.
    """
    best_obj = -1.0
    best_p = phash_grid[0]
    best_o = ocr_grid[0]
    best_stats: Dict[str, float] = {}

    for p_th in phash_grid:
        for o_th in ocr_grid:
            preds = eval_fn(p_th, o_th)
            f1 = float(f1_score(y_val_bin, preds, zero_division=0))
            fp = sum(1 for yt, yp in zip(y_val_bin, preds) if yt == 0 and yp == 1)
            tn = sum(1 for yt, yp in zip(y_val_bin, preds) if yt == 0 and yp == 0)
            fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
            obj = f1 - 0.8 * fpr
            if obj > best_obj:
                best_obj = obj
                best_p = p_th
                best_o = o_th
                best_stats = {"val_f1": round(f1, 4), "val_fpr": round(fpr, 4)}

    return best_p, best_o, best_stats
