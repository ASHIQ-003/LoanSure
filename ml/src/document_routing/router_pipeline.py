"""Unified Phase 13 document routing pipeline."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from ml.src.document_routing.feature_extractor import extract_routing_features
from ml.src.document_routing.learned_router import predict_document_learned
from ml.src.document_routing.rule_router import classify_document_rule_based
from ml.src.ocr.token_schema import OCRToken

DEFAULT_ROUTER_MODEL = Path("ml/models/v4/document_router/rf_router.joblib")


def route_document(
    image_path: str,
    tokens: Optional[List[OCRToken]] = None,
    use_learned: bool = True,
    model_path: Path = DEFAULT_ROUTER_MODEL,
) -> Dict[str, Any]:
    """Extract features and select document type & recommended processing route."""
    feats = extract_routing_features(image_path, tokens=tokens)
    if not feats.get("readable", False):
        return {"document_type": "UNKNOWN_DOCUMENT", "processing_route": "retake_or_review", "confidence": 1.0, "features": feats}

    if use_learned and model_path.exists():
        pred = predict_document_learned(feats, model_path)
        method = "learned_router"
    else:
        pred = classify_document_rule_based(feats)
        method = "rule_router"

    dt = pred["document_type"]
    route_map = {
        "STRUCTURED_INVOICE": "v3_original_table",
        "FLAT_SCAN": "v3_deskew_if_needed_table",
        "MOBILE_INVOICE_PHOTO": "v2_deskew_v3_table",
        "THERMAL_RECEIPT": "v1_thermal_heuristic",
        "FOLDED_RECEIPT": "v4_receipt_intelligence",
        "HANDWRITTEN_DOCUMENT": "v1_original_with_limitation_warning",
        "UNKNOWN_DOCUMENT": "insufficient_information_human_review",
    }
    return {
        "document_type": dt,
        "processing_route": route_map.get(dt, "v1_original"),
        "confidence": pred["confidence"],
        "reason": pred["reason"],
        "routing_method": method,
        "features": feats,
    }
