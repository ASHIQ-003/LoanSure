"""Experiment C: Pretrained Sentence-Transformer embeddings + Logistic Regression."""

import argparse
import json
from pathlib import Path
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression

from ml.src.classification.evaluate import compute_classification_metrics, measure_inference_latency_ms


def train_and_eval_embeddings(
    df: pd.DataFrame,
    out_dir: Path,
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    seed: int = 42,
) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tr = df[df["split"] == "train"]
    va = df[df["split"] == "val"]
    te = df[df["split"] == "test"]

    X_tr_txt, y_tr = tr["normalised_description"].tolist(), tr["expense_category"].tolist()
    X_va_txt, y_va = va["normalised_description"].tolist(), va["expense_category"].tolist()
    X_te_txt, y_te = te["normalised_description"].tolist(), te["expense_category"].tolist()

    embedder = SentenceTransformer(model_name, device="cpu")
    X_tr = embedder.encode(X_tr_txt, batch_size=16, normalize_embeddings=True, show_progress_bar=False)
    X_va = embedder.encode(X_va_txt, batch_size=16, normalize_embeddings=True, show_progress_bar=False)
    X_te = embedder.encode(X_te_txt, batch_size=16, normalize_embeddings=True, show_progress_bar=False)

    best_clf = None
    best_cfg = None
    best_val_f1 = -1.0

    for C in [0.5, 1.0, 2.0, 5.0, 10.0]:
        for cw in [None, "balanced"]:
            clf = LogisticRegression(C=C, class_weight=cw, max_iter=2000, random_state=seed)
            clf.fit(X_tr, y_tr)
            va_pred = clf.predict(X_va)
            va_probs = clf.predict_proba(X_va)
            m_va = compute_classification_metrics(y_va, va_pred, va_probs, list(clf.classes_))
            if m_va["macro_f1"] > best_val_f1:
                best_val_f1 = m_va["macro_f1"]
                best_clf = clf
                best_cfg = {"embedding_model": model_name, "C": C, "class_weight": cw}

    te_pred = best_clf.predict(X_te)
    te_probs = best_clf.predict_proba(X_te)
    m_te = compute_classification_metrics(y_te, te_pred, te_probs, list(best_clf.classes_))

    def _predict_texts(txts):
        embs = embedder.encode(txts, batch_size=16, normalize_embeddings=True, show_progress_bar=False)
        return best_clf.predict(embs)

    lat_ms = measure_inference_latency_ms(_predict_texts, X_te_txt)

    model_path = out_dir / "st_logreg_best.joblib"
    joblib.dump({"embedding_model": model_name, "clf": best_clf}, model_path)
    size_mb = round(model_path.stat().st_size / (1024 ** 2), 4)

    return {
        "model_name": "SentenceTransformer (all-MiniLM-L6-v2) + LogisticRegression",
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
    res = train_and_eval_embeddings(df, Path(args.out_dir), seed=args.seed)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
