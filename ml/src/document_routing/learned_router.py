"""Lightweight learned document router (RandomForest / LogisticRegression on image+layout features)."""

from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np

FEATURE_COLS = [
    "aspect_ratio",
    "skew_deg",
    "laplacian_var",
    "contrast_std",
    "brightness_mean",
    "background_std",
    "border_mean",
    "edge_density",
    "border_edge_density",
    "has_gst_keywords",
    "has_thermal_keywords",
]


def features_to_vector(features: Dict[str, Any]) -> np.ndarray:
    return np.array([[float(features.get(c, 0.0) or 0.0) for c in FEATURE_COLS]], dtype=np.float32)


def predict_document_learned(features: Dict[str, Any], model_path: Path) -> Dict[str, Any]:
    clf = joblib.load(model_path)
    vec = features_to_vector(features)
    probs = clf.predict_proba(vec)[0]
    best_i = int(np.argmax(probs))
    return {
        "document_type": str(clf.classes_[best_i]),
        "confidence": round(float(probs[best_i]), 4),
        "reason": "Learned feature classifier",
    }
