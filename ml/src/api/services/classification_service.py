"""Purchase classification service wrapping Phase 4 PurchaseClassifier."""

from typing import Any, Dict, List, Optional
from ml.src.classification.inference import PurchaseClassifier


class ClassificationService:
    def __init__(self):
        self.classifier = PurchaseClassifier()
        self.model_version = self.classifier.meta.get("selected_model", "all-MiniLM-L6-v2 + LogReg")

    def classify_items(self, line_items: List[Dict[str, Any]], default_ocr_conf: Optional[float] = None) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for item in line_items:
            ocr_c = item.get("ocr_confidence")
            if ocr_c is None:
                ocr_c = item.get("extraction_confidence", default_ocr_conf)
            pred = self.classifier.predict_one({
                "description": item.get("description", ""),
                "ocr_confidence": ocr_c,
            })
            results.append(pred)
        return results
