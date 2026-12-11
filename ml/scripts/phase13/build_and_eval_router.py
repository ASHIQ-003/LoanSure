"""Phase 13: Build grouped routing dataset (train/val only) & compare Rule vs Learned Routers."""

import csv
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from datasets import load_from_disk
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.src.document_routing.feature_extractor import extract_routing_features
from ml.src.document_routing.learned_router import FEATURE_COLS
from ml.src.document_routing.rule_router import classify_document_rule_based


def main():
    raw_dir = Path("C:/LoanTrack_data/raw")
    img_cache_dir = Path("ml/data/interim/phase13_router_imgs")
    img_cache_dir.mkdir(parents=True, exist_ok=True)

    records = []

    # 1. Indian GST Invoices (ONLY split == 'train', never 'test'!)
    ds = load_from_disk(str(raw_dir / "indian_gst_invoices" / "synthetic"))["train"]
    gst_train = [r for r in ds if r.get("split") == "train"][:150]
    for r in gst_train:
        rid = f"gst_tr_{r['id']}"
        p = img_cache_dir / f"{rid}.png"
        if not p.exists():
            r["image"].save(p)
        level = str(r.get("level", "clean"))
        layout = str(r.get("layout", "classic"))
        if layout == "thermal" and level != "photo":
            dt = "THERMAL_RECEIPT"
        elif level == "clean":
            dt = "STRUCTURED_INVOICE"
        elif level == "scan":
            dt = "FLAT_SCAN"
        else:
            dt = "MOBILE_INVOICE_PHOTO"
        feats = extract_routing_features(str(p), tokens=None)
        if feats.get("readable"):
            records.append({"record_id": rid, "source_dataset": "indian_gst_train", "layout": layout, "level": level, "document_type": dt, **feats})

    # 2. WildReceipt (train.txt indices 20..119, never test.txt!)
    wild_base = raw_dir / "wildreceipt" / "wildreceipt"
    wild_train = [json.loads(ln) for ln in open(wild_base / "train.txt", encoding="utf-8") if ln.strip()][20:120]
    for idx, obj in enumerate(wild_train, start=20):
        rid = f"wild_tr_{idx}"
        p = wild_base / obj["file_name"]
        feats = extract_routing_features(str(p), tokens=None)
        if feats.get("readable"):
            records.append({"record_id": rid, "source_dataset": "wildreceipt_train", "layout": "folded_receipt", "level": "photo", "document_type": "FOLDED_RECEIPT", **feats})

    df = pd.DataFrame(records)
    # Grouped split by record_id (70% train / 30% val)
    gss = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=42)
    tr_idx, va_idx = next(gss.split(df, df["document_type"], groups=df["record_id"]))
    df["split"] = "train"
    df.iloc[va_idx, df.columns.get_loc("split")] = "val"

    ann_dir = Path("ml/data/annotations/document_routing")
    ann_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(ann_dir / "routing_dataset.csv", index=False)

    train_df = df[df["split"] == "train"]
    val_df = df[df["split"] == "val"]

    X_tr = train_df[FEATURE_COLS].values
    y_tr = train_df["document_type"].values
    X_va = val_df[FEATURE_COLS].values
    y_va = val_df["document_type"].values

    # A. Rule-Based Router on Val
    y_pred_rule = [classify_document_rule_based(row.to_dict())["document_type"] for _, row in val_df.iterrows()]
    f1_rule = round(float(f1_score(y_va, y_pred_rule, average="macro", zero_division=0)), 4)

    # B. Logistic Regression on Val
    lr = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42))])
    lr.fit(X_tr, y_tr)
    y_pred_lr = lr.predict(X_va)
    f1_lr = round(float(f1_score(y_va, y_pred_lr, average="macro", zero_division=0)), 4)

    # C. Random Forest on Val
    rf = RandomForestClassifier(n_estimators=150, max_depth=8, class_weight="balanced", random_state=42)
    rf.fit(X_tr, y_tr)
    y_pred_rf = rf.predict(X_va)
    f1_rf = round(float(f1_score(y_va, y_pred_rf, average="macro", zero_division=0)), 4)

    model_dir = Path("ml/models/v4/document_router")
    model_dir.mkdir(parents=True, exist_ok=True)
    best_model = rf if f1_rf >= f1_lr else lr
    joblib.dump(best_model, model_dir / "rf_router.joblib")

    labels = sorted(list(set(y_va) | set(y_pred_rf)))
    cm = confusion_matrix(y_va, y_pred_rf, labels=labels).tolist()

    summary = {
        "total_records": len(df),
        "train_n": len(train_df),
        "val_n": len(val_df),
        "class_counts": df["document_type"].value_counts().to_dict(),
        "val_macro_f1": {"rule_based": f1_rule, "logreg": f1_lr, "random_forest": f1_rf},
        "labels": labels,
        "rf_confusion_matrix": cm,
        "rf_classification_report": classification_report(y_va, y_pred_rf, output_dict=True, zero_division=0),
    }

    rep_dir = Path("ml/reports/phase13")
    rep_dir.mkdir(parents=True, exist_ok=True)
    with open(rep_dir / "routing_eval_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Routing Dataset:", len(df), "records | Val Macro F1:", summary["val_macro_f1"])


if __name__ == "__main__":
    main()
