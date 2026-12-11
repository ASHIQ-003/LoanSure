"""Phase 10: Classifier V2 (cleaned weak labels + expanded train diversity) vs V1 Frozen."""

import csv
import json
from pathlib import Path

import joblib
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV

from ml.src.classification.evaluate import compute_classification_metrics
from ml.src.classification.preprocess import normalize_description


# Verifiable weak-label fixes identified in Phase 4 error analysis (WildReceipt concatenated food items)
WEAK_LABEL_FIXES = {
    "chunkchicken": "raw_materials_inventory",
    "saltedpeanuts": "raw_materials_inventory",
    "cheesefries": "raw_materials_inventory",
    "icedcoffee": "raw_materials_inventory",
    "chocchipcookie": "raw_materials_inventory",
}

# Additional diverse unseen MSME items ONLY for V2 training (never touching V1 test split!)
EXTRA_V2_TRAIN_ITEMS = [
    ("Overlock stitching machine 4 thread", "machinery_equipment"),
    ("Commercial wet grinder 2L", "machinery_equipment"),
    ("Milk chilling vat 500L", "machinery_equipment"),
    ("Electric chaff cutter 3HP", "machinery_equipment"),
    ("Poultry brooder heater automatic", "machinery_equipment"),
    ("Hydraulic jack 5 ton workshop", "machinery_equipment"),
    ("Polyester lining cloth roll 50m", "raw_materials_inventory"),
    ("Cattle mineral block 5kg", "raw_materials_inventory"),
    ("Broiler finisher feed 50kg", "raw_materials_inventory"),
    ("Refined palm oil 15L tin", "raw_materials_inventory"),
    ("Display glass counter 4ft", "furniture_fixtures"),
    ("Steel slotted angle rack 6ft", "furniture_fixtures"),
    ("Tailoring cutting shears 12 inch", "tools_accessories"),
    ("Torque wrench 1/2 inch drive", "tools_accessories"),
    ("Monthly shop electricity bill", "rent_utilities"),
    ("Commercial workshop rent", "rent_utilities"),
    ("Tempo goods carrier freight", "transportation_logistics"),
    ("Lorry transport bill", "transportation_logistics"),
    ("Sewing machine belt and servicing", "repairs_maintenance"),
    ("Compressor motor repair", "repairs_maintenance"),
    ("Shop signboard vinyl printing", "marketing_services"),
    ("Accounting and GST return filing", "marketing_services"),
    ("Fire extinguisher 6kg ABC", "other_approved_expenses"),
    ("First aid box industrial", "other_approved_expenses"),
]


def main():
    v1_df = pd.read_csv("ml/data/annotations/purchase_classification/purchase_classification_dataset.csv")
    v2_df = v1_df.copy()

    # Clean verifiable weak-label noise in train/val (never modify test labels!)
    for idx, row in v2_df.iterrows():
        if row["split"] != "test" and row["normalised_description"] in WEAK_LABEL_FIXES:
            v2_df.at[idx, "expense_category"] = WEAK_LABEL_FIXES[row["normalised_description"]]
            v2_df.at[idx, "reviewer_status"] = "REVIEWED_WEAK_LABEL_CLEANED"

    # Append extra V2 training items strictly to split='train'
    extra_rows = []
    existing_norms = set(v2_df["normalised_description"])
    for i, (desc, cat) in enumerate(EXTRA_V2_TRAIN_ITEMS):
        norm = normalize_description(desc)
        if norm in existing_norms:
            continue
        extra_rows.append({
            "record_id": f"v2_syn_{i:04d}",
            "original_description": desc,
            "normalised_description": norm,
            "family_group": f"v2_extra_{i}",
            "expense_category": cat,
            "source_dataset": "LoanTrack_V2_Synthetic_Expansion",
            "source_document_id": f"v2_doc_{i}",
            "original_hsn_code": "",
            "annotation_method": "curated_v2_expansion",
            "reviewer_status": "SYNTHETIC_LABEL",
            "label_confidence": 0.95,
            "is_synthetic": True,
            "split": "train",
        })
    v2_df = pd.concat([v2_df, pd.DataFrame(extra_rows)], ignore_index=True)

    v2_ds_path = Path("ml/data/annotations/purchase_classification/purchase_classification_v2.csv")
    v2_df.to_csv(v2_ds_path, index=False)

    tr = v2_df[v2_df["split"] == "train"]
    va = v2_df[v2_df["split"] == "val"]
    te = v2_df[v2_df["split"] == "test"]  # Exact same held-out test split as V1!

    X_tr, y_tr = tr["normalised_description"].tolist(), tr["expense_category"].tolist()
    X_va, y_va = va["normalised_description"].tolist(), va["expense_category"].tolist()
    X_te, y_te = te["normalised_description"].tolist(), te["expense_category"].tolist()

    # Load V1 frozen model for fair head-to-head on exact same test split
    v1_loaded = joblib.load("ml/models/purchase_classifier/st_logreg_best.joblib")
    embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
    emb_tr = embedder.encode(X_tr, batch_size=16, normalize_embeddings=True, show_progress_bar=False)
    emb_va = embedder.encode(X_va, batch_size=16, normalize_embeddings=True, show_progress_bar=False)
    emb_te = embedder.encode(X_te, batch_size=16, normalize_embeddings=True, show_progress_bar=False)

    v1_preds = v1_loaded["clf"].predict(emb_te)
    v1_probs = v1_loaded["clf"].predict_proba(emb_te)
    m_v1 = compute_classification_metrics(y_te, v1_preds, v1_probs, list(v1_loaded["clf"].classes_))

    # Train V2 MiniLM + LogReg (tune C on val)
    best_clf, best_c, best_val = None, 5.0, -1.0
    for C in [1.0, 2.0, 5.0, 10.0]:
        clf = LogisticRegression(C=C, max_iter=2000, random_state=42)
        clf.fit(emb_tr, y_tr)
        m_va = compute_classification_metrics(y_va, clf.predict(emb_va), clf.predict_proba(emb_va), list(clf.classes_))
        if m_va["macro_f1"] > best_val:
            best_val = m_va["macro_f1"]
            best_clf = clf
            best_c = C

    m_v2_st = compute_classification_metrics(y_te, best_clf.predict(emb_te), best_clf.predict_proba(emb_te), list(best_clf.classes_))

    # Save V2 model separately (never overwrite V1!)
    v2_model_dir = Path("ml/models/v2/purchase_classifier")
    v2_model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"embedding_model": "sentence-transformers/all-MiniLM-L6-v2", "clf": best_clf}, v2_model_dir / "st_logreg_v2.joblib")

    # Compare V2 TF-IDF LogReg & LinearSVM on same V2 train / V1 test
    lr_pipe = Pipeline([
        ("tfidf", FeatureUnion([("w", TfidfVectorizer(ngram_range=(1, 2))), ("c", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)))])),
        ("clf", LogisticRegression(C=5.0, class_weight="balanced", max_iter=2000, random_state=42)),
    ]).fit(X_tr, y_tr)
    m_v2_lr = compute_classification_metrics(y_te, lr_pipe.predict(X_te), lr_pipe.predict_proba(X_te), list(lr_pipe.classes_))

    svm_pipe = Pipeline([
        ("tfidf", FeatureUnion([("w", TfidfVectorizer(ngram_range=(1, 2))), ("c", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)))])),
        ("clf", CalibratedClassifierCV(LinearSVC(C=1.0, class_weight="balanced", random_state=42, max_iter=3000), cv=3)),
    ]).fit(X_tr, y_tr)
    m_v2_svm = compute_classification_metrics(y_te, svm_pipe.predict(X_te), svm_pipe.predict_proba(X_te), list(svm_pipe.classes_))

    comp = [
        {"model": "V1 MiniLM + LogReg (Frozen)", "train_n": len(v1_df[v1_df["split"]=="train"]), "test_acc": m_v1["accuracy"], "test_macro_f1": m_v1["macro_f1"], "test_top2": m_v1["top2_accuracy"], "unknown_f1": m_v1["unknown_f1"]},
        {"model": f"V2 MiniLM + LogReg (C={best_c})", "train_n": len(X_tr), "test_acc": m_v2_st["accuracy"], "test_macro_f1": m_v2_st["macro_f1"], "test_top2": m_v2_st["top2_accuracy"], "unknown_f1": m_v2_st["unknown_f1"]},
        {"model": "V2 TF-IDF + LogReg", "train_n": len(X_tr), "test_acc": m_v2_lr["accuracy"], "test_macro_f1": m_v2_lr["macro_f1"], "test_top2": m_v2_lr["top2_accuracy"], "unknown_f1": m_v2_lr["unknown_f1"]},
        {"model": "V2 TF-IDF + LinearSVM", "train_n": len(X_tr), "test_acc": m_v2_svm["accuracy"], "test_macro_f1": m_v2_svm["macro_f1"], "test_top2": m_v2_svm["top2_accuracy"], "unknown_f1": m_v2_svm["unknown_f1"]},
    ]
    Path("ml/reports/phase10").mkdir(parents=True, exist_ok=True)
    with open("ml/reports/phase10/classifier_v2_comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(comp[0].keys()))
        w.writeheader()
        w.writerows(comp)
    print(json.dumps(comp, indent=2))


if __name__ == "__main__":
    main()
