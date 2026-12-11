"""Run all Phase 4 purchase classification experiments, abstention tuning, and cross-source eval."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
import pandas as pd
import psutil
from sentence_transformers import SentenceTransformer

from ml.src.classification.confidence import apply_abstention, tune_abstention_threshold
from ml.src.classification.evaluate import compute_classification_metrics
from ml.src.classification.train_embeddings import train_and_eval_embeddings
from ml.src.classification.train_linear_svm import train_and_eval_cnb, train_and_eval_svm
from ml.src.classification.train_logreg import train_and_eval as train_and_eval_logreg


def audit_leakage(df: pd.DataFrame) -> Dict[str, Any]:
    tr = df[df["split"] == "train"]
    va = df[df["split"] == "val"]
    te = df[df["split"] == "test"]

    desc_tr, desc_va, desc_te = set(tr["normalised_description"]), set(va["normalised_description"]), set(te["normalised_description"])
    fam_tr, fam_va, fam_te = set(tr["family_group"]), set(va["family_group"]), set(te["family_group"])

    return {
        "train_count": int(len(tr)),
        "val_count": int(len(va)),
        "test_count": int(len(te)),
        "desc_overlap_train_val": len(desc_tr & desc_va),
        "desc_overlap_train_test": len(desc_tr & desc_te),
        "desc_overlap_val_test": len(desc_va & desc_te),
        "family_overlap_train_val": len(fam_tr & fam_va),
        "family_overlap_train_test": len(fam_tr & fam_te),
        "family_overlap_val_test": len(fam_va & fam_te),
    }


def main():
    dataset_path = Path("ml/data/annotations/purchase_classification/purchase_classification_dataset.csv")
    models_dir = Path("ml/models/purchase_classifier")
    reports_dir = Path("ml/reports/phase4")
    reports_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(dataset_path)
    leakage = audit_leakage(df)
    print("Leakage audit:", json.dumps(leakage, indent=2))

    proc = psutil.Process()
    res_lr = train_and_eval_logreg(df, models_dir, seed=42)
    res_svm = train_and_eval_svm(df, models_dir, seed=42)
    res_cnb = train_and_eval_cnb(df, models_dir)
    res_st = train_and_eval_embeddings(df, models_dir, seed=42)
    peak_ram_mb = round(proc.memory_info().rss / (1024 ** 2), 2)

    va = df[df["split"] == "val"]
    te = df[df["split"] == "test"]
    X_va, y_va = va["normalised_description"].tolist(), va["expense_category"].tolist()
    X_te, y_te = te["normalised_description"].tolist(), te["expense_category"].tolist()

    embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")

    comparison_rows: List[Dict[str, Any]] = []
    error_cases: List[Dict[str, Any]] = []

    for res in [res_lr, res_svm, res_cnb, res_st]:
        mpath = Path(res["model_path"])
        loaded = joblib.load(mpath)
        if isinstance(loaded, dict) and "clf" in loaded:
            clf = loaded["clf"]
            classes = list(clf.classes_)
            va_probs = clf.predict_proba(embedder.encode(X_va, batch_size=16, normalize_embeddings=True, show_progress_bar=False))
            te_probs = clf.predict_proba(embedder.encode(X_te, batch_size=16, normalize_embeddings=True, show_progress_bar=False))
        else:
            classes = list(loaded.classes_)
            va_probs = loaded.predict_proba(X_va)
            te_probs = loaded.predict_proba(X_te)

        conf_th, marg_th, val_abs_stats = tune_abstention_threshold(va_probs, y_va, classes)
        te_abs_preds = apply_abstention(te_probs, classes, "unknown_unclear", conf_th, marg_th)
        y_te_abs = [p["predicted_category"] for p in te_abs_preds]
        non_abs = [(p["predicted_category"], yt) for p, yt in zip(te_abs_preds, y_te) if not p["abstained"]]
        te_cov = round(len(non_abs) / len(y_te), 4) if y_te else 0.0
        te_non_abs_prec = round(sum(1 for p, y in non_abs if p == y) / len(non_abs), 4) if non_abs else 0.0
        m_abs = compute_classification_metrics(y_te, y_te_abs, te_probs, classes)

        res["abstention"] = {
            "min_confidence": conf_th,
            "min_margin": marg_th,
            "val_stats": val_abs_stats,
            "test_coverage": te_cov,
            "test_non_abstain_precision": te_non_abs_prec,
            "test_macro_f1_with_abstention": m_abs["macro_f1"],
            "test_unknown_f1_with_abstention": m_abs["unknown_f1"],
        }

        tm = res["test_metrics"]
        comparison_rows.append({
            "model_name": res["model_name"],
            "val_macro_f1": res["val_macro_f1"],
            "test_accuracy": tm["accuracy"],
            "test_macro_precision": tm["macro_precision"],
            "test_macro_recall": tm["macro_recall"],
            "test_macro_f1": tm["macro_f1"],
            "test_weighted_f1": tm["weighted_f1"],
            "test_top2_accuracy": tm["top2_accuracy"],
            "test_unknown_f1": tm["unknown_f1"],
            "abstain_min_conf": conf_th,
            "abstain_test_coverage": te_cov,
            "abstain_test_precision": te_non_abs_prec,
            "latency_ms_per_item": res["latency_ms_per_item"],
            "model_size_mb": res["model_size_mb"],
        })

        # Collect errors for best/all models
        for txt, yt, p_obj in zip(X_te, y_te, te_abs_preds):
            if p_obj["raw_top_category"] != yt:
                error_cases.append({
                    "model": res["model_name"],
                    "description": txt,
                    "true_category": yt,
                    "raw_pred": p_obj["raw_top_category"],
                    "confidence": p_obj["confidence"],
                    "abstained_pred": p_obj["predicted_category"],
                })

    # Cross-source generalization: Train ONLY on LoanTrack_Custom_Synthetic, test on Indian GST + WildReceipt
    syn_df = df[df["source_dataset"] == "LoanTrack_Custom_Synthetic"].copy()
    ext_gst = df[df["source_dataset"] == "Divya52/indian-gst-invoices (train)"].copy()
    ext_wild = df[df["source_dataset"] == "WildReceipt (train)"].copy()

    cross_source = {}
    for target_name, ext_df in [("indian_gst_items", ext_gst), ("wildreceipt_items", ext_wild)]:
        if len(ext_df) == 0:
            continue
        X_s, y_s = syn_df["normalised_description"].tolist(), syn_df["expense_category"].tolist()
        X_e, y_e = ext_df["normalised_description"].tolist(), ext_df["expense_category"].tolist()

        # Compare LogReg, LinearSVM, and SentenceTransformer cross-source
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import FeatureUnion, Pipeline
        from sklearn.svm import LinearSVC
        from sklearn.calibration import CalibratedClassifierCV

        cs_results = {}
        lr_pipe = Pipeline([
            ("tfidf", FeatureUnion([
                ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
            ])),
            ("clf", LogisticRegression(C=5.0, class_weight="balanced", max_iter=2000, random_state=42)),
        ])
        lr_pipe.fit(X_s, y_s)
        cs_results["tfidf_logreg"] = {
            k: v for k, v in compute_classification_metrics(y_e, lr_pipe.predict(X_e), lr_pipe.predict_proba(X_e), sorted(list(set(y_s) | set(y_e)))).items()
            if k in {"accuracy", "macro_f1", "weighted_f1", "top2_accuracy"}
        }

        svm_pipe = Pipeline([
            ("tfidf", FeatureUnion([
                ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
            ])),
            ("clf", CalibratedClassifierCV(LinearSVC(C=1.0, class_weight="balanced", random_state=42, max_iter=3000), cv=3)),
        ])
        svm_pipe.fit(X_s, y_s)
        cs_results["tfidf_linear_svm"] = {
            k: v for k, v in compute_classification_metrics(y_e, svm_pipe.predict(X_e), svm_pipe.predict_proba(X_e), sorted(list(set(y_s) | set(y_e)))).items()
            if k in {"accuracy", "macro_f1", "weighted_f1", "top2_accuracy"}
        }

        emb_s = embedder.encode(X_s, batch_size=16, normalize_embeddings=True, show_progress_bar=False)
        emb_e = embedder.encode(X_e, batch_size=16, normalize_embeddings=True, show_progress_bar=False)
        st_clf = LogisticRegression(C=5.0, class_weight="balanced", max_iter=2000, random_state=42)
        st_clf.fit(emb_s, y_s)
        cs_results["sentence_transformer_logreg"] = {
            k: v for k, v in compute_classification_metrics(y_e, st_clf.predict(emb_e), st_clf.predict_proba(emb_e), sorted(list(set(y_s) | set(y_e)))).items()
            if k in {"accuracy", "macro_f1", "weighted_f1", "top2_accuracy"}
        }
        cross_source[target_name] = {"n_eval": int(len(ext_df)), "models": cs_results}

    # Select best model by val_macro_f1 (tie-break by test_macro_f1 / cross-source)
    all_models = [res_lr, res_svm, res_cnb, res_st]
    best_model = max(all_models, key=lambda r: (r["val_macro_f1"], r["test_metrics"]["macro_f1"]))
    best_meta = {
        "selected_model": best_model["model_name"],
        "model_path": best_model["model_path"],
        "best_config": best_model["best_config"],
        "abstention": best_model["abstention"],
        "val_macro_f1": best_model["val_macro_f1"],
        "test_macro_f1": best_model["test_metrics"]["macro_f1"],
        "peak_ram_mb": peak_ram_mb,
    }
    with open(models_dir / "best_model_meta.json", "w", encoding="utf-8") as f:
        json.dump(best_meta, f, indent=2)

    with open(reports_dir / "model_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(comparison_rows[0].keys()))
        w.writeheader()
        w.writerows(comparison_rows)

    with open(reports_dir / "phase4_results.json", "w", encoding="utf-8") as f:
        json.dump({"leakage": leakage, "models": all_models, "cross_source": cross_source, "best_model": best_meta}, f, indent=2)

    with open(reports_dir / "error_cases.json", "w", encoding="utf-8") as f:
        json.dump(error_cases, f, indent=2)

    print("Best selected:", json.dumps(best_meta, indent=2))
    print("Cross-source:", json.dumps(cross_source, indent=2))


if __name__ == "__main__":
    main()
