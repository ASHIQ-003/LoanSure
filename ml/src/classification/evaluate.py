"""Evaluation utilities for LoanTrack Phase 4 purchase classification."""

import time
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def compute_classification_metrics(
    y_true: List[str],
    y_pred: List[str],
    probs: Optional[np.ndarray],
    classes: List[str],
    unknown_label: str = "unknown_unclear",
) -> Dict[str, Any]:
    acc = float(accuracy_score(y_true, y_pred))
    macro_p = float(precision_score(y_true, y_pred, average="macro", zero_division=0))
    macro_r = float(recall_score(y_true, y_pred, average="macro", zero_division=0))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))

    top2_acc = None
    if probs is not None:
        cls_to_idx = {c: i for i, c in enumerate(classes)}
        hits = 0
        for yt, row in zip(y_true, probs):
            top2 = np.argsort(-row)[:2]
            if cls_to_idx.get(yt, -1) in top2:
                hits += 1
        top2_acc = round(hits / max(1, len(y_true)), 4)

    rep = classification_report(y_true, y_pred, labels=classes, output_dict=True, zero_division=0)
    unk_f1 = round(float(rep.get(unknown_label, {}).get("f1-score", 0.0)), 4)
    cm = confusion_matrix(y_true, y_pred, labels=classes).tolist()

    return {
        "accuracy": round(acc, 4),
        "macro_precision": round(macro_p, 4),
        "macro_recall": round(macro_r, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "top2_accuracy": top2_acc,
        "unknown_f1": unk_f1,
        "per_class": {c: rep.get(c, {}) for c in classes},
        "confusion_matrix": cm,
        "classes": classes,
    }


def measure_inference_latency_ms(predict_fn, texts: List[str], repeats: int = 3) -> float:
    if not texts:
        return 0.0
    _ = predict_fn(texts[: min(5, len(texts))])  # warm-up
    t0 = time.perf_counter()
    for _ in range(repeats):
        _ = predict_fn(texts)
    dt_ms = ((time.perf_counter() - t0) * 1000.0) / (repeats * len(texts))
    return round(dt_ms, 4)
