"""Pilot fine-tuning & evaluation script using exported Gold Annotation JSON/CSV."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC


def load_annotations(path: Path) -> List[Dict[str, Any]]:
    if path.suffix.lower() == ".csv":
        with open(path, "r", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "records" in data:
        return list(data["records"])
    if isinstance(data, list):
        return data
    raise ValueError("Unsupported JSON structure: expected list or {'records': [...]}.")


def _is_truthy(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"1", "true", "yes"}


def train_and_evaluate(
    input_path: Path,
    output_dir: Path,
    include_synthetic: bool = False,
) -> Dict[str, Any]:
    rows = load_annotations(input_path)
    texts: List[str] = []
    labels: List[str] = []

    for r in rows:
        if not include_synthetic and _is_truthy(r.get("is_synthetic_demo", False)):
            continue
        status = str(r.get("adjudication_status", "")).upper()
        if status not in {"ADJUDICATED", "AGREED"}:
            continue
        desc = str(r.get("purchase_description", "")).strip()
        label = str(r.get("adjudicated_category") or r.get("human_category") or "").strip()
        if desc and label:
            texts.append(desc)
            labels.append(label)

    if len(texts) < 4 or len(set(labels)) < 2:
        raise ValueError(
            f"Insufficient adjudicated samples ({len(texts)} rows, {len(set(labels))} classes). "
            "Need at least 4 rows across >=2 classes."
        )

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1)),
        ("clf", LinearSVC(class_weight="balanced", random_state=42)),
    ])

    metrics: Dict[str, Any] = {
        "samples": len(texts),
        "classes": sorted(set(labels)),
        "include_synthetic": include_synthetic,
    }

    if len(texts) >= 10:
        X_tr, X_te, y_tr, y_te = train_test_split(
            texts, labels, test_size=0.2, random_state=42, stratify=labels if min(labels.count(c) for c in set(labels)) >= 2 else None
        )
        pipeline.fit(X_tr, y_tr)
        preds = pipeline.predict(X_te)
        metrics["eval_split"] = "80/20"
        metrics["accuracy"] = round(float(accuracy_score(y_te, preds)), 4)
        metrics["macro_f1"] = round(float(f1_score(y_te, preds, average="macro", zero_division=0)), 4)
    else:
        pipeline.fit(texts, labels)
        preds = pipeline.predict(texts)
        metrics["eval_split"] = "train_fit_only_small_pilot"
        metrics["train_accuracy"] = round(float(accuracy_score(labels, preds)), 4)

    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / "pilot_gold_svm.joblib"
    metrics_path = output_dir / "pilot_gold_metrics.json"
    joblib.dump(pipeline, model_path)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return {"model_path": str(model_path), "metrics_path": str(metrics_path), "metrics": metrics}


def main() -> None:
    parser = argparse.ArgumentParser(description="Train LoanTrack category model from exported Gold Annotations.")
    parser.add_argument("--input", required=True, type=Path, help="Path to exported annotations JSON or CSV.")
    parser.add_argument("--output-dir", default=Path("ml/models/pilot_gold"), type=Path)
    parser.add_argument("--include-synthetic", action="store_true", help="Include synthetic demo records for smoke tests.")
    args = parser.parse_args()
    result = train_and_evaluate(args.input, args.output_dir, include_synthetic=args.include_synthetic)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
