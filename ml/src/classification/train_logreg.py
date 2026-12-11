"""Experiment A: TF-IDF + Logistic Regression baseline for LoanTrack Phase 4."""

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from ml.src.classification.evaluate import compute_classification_metrics, measure_inference_latency_ms


def build_tfidf(mode: str):
    if mode == "word":
        return TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
    if mode == "char":
        return TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1, sublinear_tf=True)
    if mode == "word_char":
        return FeatureUnion([
            ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1, sublinear_tf=True)),
        ])
    raise ValueError(f"Unknown mode: {mode}")


def train_and_eval(df: pd.DataFrame, out_dir: Path, seed: int = 42) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tr = df[df["split"] == "train"]
    va = df[df["split"] == "val"]
    te = df[df["split"] == "test"]
    classes = sorted(df["expense_category"].unique().tolist())

    X_tr, y_tr = tr["normalised_description"].tolist(), tr["expense_category"].tolist()
    X_va, y_va = va["normalised_description"].tolist(), va["expense_category"].tolist()
    X_te, y_te = te["normalised_description"].tolist(), te["expense_category"].tolist()

    best_pipe = None
    best_cfg = None
    best_val_f1 = -1.0
    trials: List[Dict[str, Any]] = []

    for mode in ["word", "char", "word_char"]:
        for C in [0.5, 1.0, 2.0, 5.0, 10.0]:
            for cw in [None, "balanced"]:
                pipe = Pipeline([
                    ("tfidf", build_tfidf(mode)),
                    ("clf", LogisticRegression(C=C, class_weight=cw, max_iter=2000, random_state=seed)),
                ])
                pipe.fit(X_tr, y_tr)
                va_pred = pipe.predict(X_va)
                va_probs = pipe.predict_proba(X_va)
                m_va = compute_classification_metrics(y_va, va_pred, va_probs, list(pipe.classes_))
                trials.append({"mode": mode, "C": C, "class_weight": str(cw), "val_macro_f1": m_va["macro_f1"], "val_acc": m_va["accuracy"]})
                if m_va["macro_f1"] > best_val_f1:
                    best_val_f1 = m_va["macro_f1"]
                    best_pipe = pipe
                    best_cfg = {"mode": mode, "C": C, "class_weight": cw}

    te_pred = best_pipe.predict(X_te)
    te_probs = best_pipe.predict_proba(X_te)
    m_te = compute_classification_metrics(y_te, te_pred, te_probs, list(best_pipe.classes_))
    lat_ms = measure_inference_latency_ms(best_pipe.predict, X_te)

    model_path = out_dir / "logreg_best.joblib"
    joblib.dump(best_pipe, model_path)
    size_mb = round(model_path.stat().st_size / (1024 ** 2), 4)

    return {
        "model_name": "TF-IDF + LogisticRegression",
        "best_config": best_cfg,
        "val_macro_f1": round(best_val_f1, 4),
        "test_metrics": m_te,
        "latency_ms_per_item": lat_ms,
        "model_size_mb": size_mb,
        "model_path": str(model_path),
        "trials": trials,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="ml/data/annotations/purchase_classification/purchase_classification_dataset.csv")
    parser.add_argument("--out-dir", default="ml/models/purchase_classifier")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    df = pd.read_csv(args.dataset)
    res = train_and_eval(df, Path(args.out_dir), seed=args.seed)
    print(json.dumps({k: v for k, v in res.items() if k != "trials"}, indent=2))


if __name__ == "__main__":
    main()
