"""Phase 13 unit tests for document routing and receipt intelligence."""

from pathlib import Path

import cv2
import numpy as np

from ml.src.document_routing.feature_extractor import extract_routing_features
from ml.src.document_routing.router_pipeline import route_document
from ml.src.document_routing.rule_router import classify_document_rule_based
from ml.src.ocr.token_schema import OCRToken, PageOCRResult
from ml.src.receipt_intelligence.receipt_extractor import extract_receipt_items
from ml.src.receipt_intelligence.receipt_preprocessor import preprocess_receipt_image


def test_feature_extractor_and_router(tmp_path: Path):
    # Clean uniform digital image -> STRUCTURED_INVOICE
    clean = np.full((800, 600, 3), 255, dtype=np.uint8)
    cv2.putText(clean, "TAX INVOICE", (150, 250), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2)
    p_clean = tmp_path / "clean.png"
    cv2.imwrite(str(p_clean), clean)
    feats = extract_routing_features(str(p_clean))
    assert feats["readable"] is True
    rule_pred = classify_document_rule_based(feats)
    assert rule_pred["document_type"] == "STRUCTURED_INVOICE"

    res = route_document(str(p_clean), use_learned=True)
    assert res["document_type"] in {
        "STRUCTURED_INVOICE", "FLAT_SCAN", "MOBILE_INVOICE_PHOTO", "THERMAL_RECEIPT", "FOLDED_RECEIPT"
    }
    assert "processing_route" in res


def test_receipt_preprocessor_and_extractor():
    img = np.full((400, 300, 3), 120, dtype=np.uint8)
    proc, meta = preprocess_receipt_image(img)
    assert proc.shape[:2] == img.shape[:2]
    assert "clahe_luminance_1.8" in meta["preprocessing_ops"]

    tokens = [
        OCRToken("t1", 1, "STORE NAME", 0.95, 20, 10, 150, 30, 0),
        OCRToken("t2", 1, "123 MAIN ST", 0.95, 20, 35, 160, 55, 1),
        OCRToken("t3", 1, "ICED COFFEE", 0.92, 20, 80, 160, 100, 2),
        OCRToken("t4", 1, "4.50", 0.94, 220, 82, 270, 102, 3),
        OCRToken("t5", 1, "TOTAL", 0.96, 20, 130, 90, 150, 4),
        OCRToken("t6", 1, "4.50", 0.96, 220, 130, 270, 150, 5),
    ]
    page = PageOCRResult(1, 300, 400, tokens)
    items = extract_receipt_items([page])
    assert len(items) == 1
    assert items[0]["description"] == "ICED COFFEE"
    assert items[0]["line_total"] == 4.50
