"""Experiment B & D: TF-IDF + Linear SVM (calibrated) and Complement Naive Bayes."""

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from ml.src.classification.evaluate import compute_classification_metrics, measure_inference_latency_ms
from ml.src.classification.train_logreg import build_tfidf


def train_and_eval_svm(df: pd.DataFrame, out_dir: Path, seed: int = 42) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tr = df[df["split"] == "train"]
    va = df[df["split"] == "val"]
    te = df[df["split"] == "test"]

    X_tr, y_tr = tr["normalised_description"].tolist(), tr["expense_category"].tolist()
    X_va, y_va = va["normalised_description"].tolist(), va["expense_category"].tolist()
    X_te, y_te = te["normalised_description"].tolist(), te["expense_category"].tolist()

    best_pipe = None
    best_cfg = None
    best_val_f1 = -1.0

    for mode in ["word", "char", "word_char"]:
        for C in [0.25, 0.5, 1.0, 2.0, 5.0]:
            for cw in [None, "balanced"]:
                base_svm = LinearSVC(C=C, class_weight=cw, random_state=seed, max_iter=3000)
                cal_svm = CalibratedClassifierCV(base_svm, cv=3, method="sigmoid")
                pipe = Pipeline([
                    ("tfidf", build_tfidf(mode)),
                    ("clf", cal_svm),
                ])
                pipe.fit(X_tr, y_tr)
                va_pred = pipe.predict(X_va)
                va_probs = pipe.predict_proba(X_va)
                m_va = compute_classification_metrics(y_va, va_pred, va_probs, list(pipe.classes_))
                if m_va["macro_f1"] > best_val_f1:
                    best_val_f1 = m_va["macro_f1"]
                    best_pipe = pipe
                    best_cfg = {"mode": mode, "C": C, "class_weight": cw, "calibration": "sigmoid_cv3"}

    te_pred = best_pipe.predict(X_te)
    te_probs = best_pipe.predict_proba(X_te)
    m_te = compute_classification_metrics(y_te, te_pred, te_probs, list(best_pipe.classes_))
    lat_ms = measure_inference_latency_ms(best_pipe.predict, X_te)

    model_path = out_dir / "linear_svm_best.joblib"
    joblib.dump(best_pipe, model_path)
    size_mb = round(model_path.stat().st_size / (1024 ** 2), 4)

    return {
        "model_name": "TF-IDF + LinearSVM (Calibrated)",
        "best_config": best_cfg,
        "val_macro_f1": round(best_val_f1, 4),
        "test_metrics": m_te,
        "latency_ms_per_item": lat_ms,
        "model_size_mb": size_mb,
        "model_path": str(model_path),
    }


def train_and_eval_cnb(df: pd.DataFrame, out_dir: Path) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tr = df[df["split"] == "train"]
    va = df[df["split"] == "val"]
    te = df[df["split"] == "test"]

    X_tr, y_tr = tr["normalised_description"].tolist(), tr["expense_category"].tolist()
    X_va, y_va = va["normalised_description"].tolist(), va["expense_category"].tolist()
    X_te, y_te = te["normalised_description"].tolist(), te["expense_category"].tolist()

    best_pipe = None
    best_cfg = None
    best_val_f1 = -1.0

    for mode in ["word", "char", "word_char"]:
        for alpha in [0.1, 0.5, 1.0]:
            pipe = Pipeline([
                ("tfidf", build_tfidf(mode)),
                ("clf", ComplementNB(alpha=alpha)),
            ])
            pipe.fit(X_tr, y_tr)
            va_pred = pipe.predict(X_va)
            va_probs = pipe.predict_proba(X_va)
            m_va = compute_classification_metrics(y_va, va_pred, va_probs, list(pipe.classes_))
            if m_va["macro_f1"] > best_val_f1:
                best_val_f1 = m_va["macro_f1"]
                best_pipe = pipe
                best_cfg = {"mode": mode, "alpha": alpha}

    te_pred = best_pipe.predict(X_te)
    te_probs = best_pipe.predict_proba(X_te)
    m_te = compute_classification_metrics(y_te, te_pred, te_probs, list(best_pipe.classes_))
    lat_ms = measure_inference_latency_ms(best_pipe.predict, X_te)

    model_path = out_dir / "complement_nb_best.joblib"
    joblib.dump(best_pipe, model_path)
    size_mb = round(model_path.stat().st_size / (1024 ** 2), 4)

    return {
        "model_name": "TF-IDF + ComplementNB",
        "best_config": best_cfg,
        "val_macro_f1": round(best_val_f1, 4),
        "test_metrics": m_te,
        "latency_ms_per_item": lat_ms,
        "model_size_mb": size_mb,
        "model_path": str(model_path),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="ml/data/annotations/purchase_classification/purchase_classification_dataset.csv")
    parser.add_argument("--out-dir", default="ml/models/purchase_classifier")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    df = pd.read_csv(args.dataset)
    res_svm = train_and_eval_svm(df, Path(args.out_dir), seed=args.seed)
    res_cnb = train_and_eval_cnb(df, Path(args.out_dir))
    print(json.dumps([res_svm, res_cnb], indent=2))


if __name__ == "__main__":
    main()
