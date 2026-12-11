"""API-ready purchase-category classification inference for LoanTrack Phase 4."""

import json
from pathlib import Path
from typing import Any, Dict, Optional

import joblib

from ml.src.classification.confidence import apply_abstention
from ml.src.classification.preprocess import is_valid_description, normalize_description


class PurchaseClassifier:
    def __init__(self, model_dir: str = "ml/models/purchase_classifier"):
        self.model_dir = Path(model_dir)
        meta_path = self.model_dir / "best_model_meta.json"
        with open(meta_path, "r", encoding="utf-8") as f:
            self.meta = json.load(f)

        self.model_path = Path(self.meta["model_path"])
        self.abstention_cfg = self.meta.get("abstention", {})
        self.min_conf = float(self.abstention_cfg.get("min_confidence", 0.35))
        self.min_margin = float(self.abstention_cfg.get("min_margin", 0.08))

        loaded = joblib.load(self.model_path)
        if isinstance(loaded, dict) and "clf" in loaded:
            from sentence_transformers import SentenceTransformer

            self.embedder = SentenceTransformer(loaded["embedding_model"], device="cpu")
            self.clf = loaded["clf"]
            self.classes = list(self.clf.classes_)
            self._is_embedding = True
        else:
            self.embedder = None
            self.clf = loaded
            self.classes = list(self.clf.classes_)
            self._is_embedding = False

    def predict_one(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        orig_desc = str(payload.get("description") or "").strip()
        ocr_conf = payload.get("ocr_confidence")

        if not is_valid_description(orig_desc):
            return {
                "predicted_category": "unknown_unclear",
                "alternatives": [],
                "confidence": 0.0,
                "ocr_confidence": ocr_conf,
                "abstained": True,
                "review_required": True,
                "explanation": "Description is empty or lacks valid alphabetic tokens.",
            }

        norm = normalize_description(orig_desc)
        if self._is_embedding:
            vec = self.embedder.encode([norm], batch_size=1, normalize_embeddings=True, show_progress_bar=False)
            probs = self.clf.predict_proba(vec)
        else:
            probs = self.clf.predict_proba([norm])

        res = apply_abstention(probs, self.classes, "unknown_unclear", self.min_conf, self.min_margin)[0]

        low_ocr = ocr_conf is not None and float(ocr_conf) < 0.75
        low_cls = res["confidence"] < 0.55
        review_req = bool(res["abstained"] or res["predicted_category"] == "unknown_unclear" or low_ocr or low_cls)

        reasons = []
        if res["abstained"]:
            reasons.append(f"Model abstained (top={res['raw_top_category']} @ {res['confidence']:.2f}, margin={res['margin']:.2f}).")
        else:
            reasons.append(f"Classified as {res['predicted_category']} (confidence={res['confidence']:.2f}) via {self.meta['selected_model']}.")
        if low_ocr:
            reasons.append(f"Low OCR confidence ({float(ocr_conf):.2f} < 0.75) triggers human review.")

        return {
            "predicted_category": res["predicted_category"],
            "alternatives": res["alternatives"],
            "confidence": res["confidence"],
            "ocr_confidence": ocr_conf,
            "abstained": res["abstained"],
            "review_required": review_req,
            "explanation": " ".join(reasons),
        }
