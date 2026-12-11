"""Unit tests for LoanTrack Phase 4 purchase classification and preprocessing."""

from ml.src.classification.preprocess import is_valid_description, normalize_description
from ml.src.classification.inference import PurchaseClassifier


def test_preprocess_preserves_specs():
    assert normalize_description("Industrial sewing machine, heavy duty, 550W") == "industrial sewing machine heavy duty 550w"
    assert normalize_description("Basmati Rice 25 kg Bag") == "basmati rice 25 kg bag"
    assert is_valid_description("Industrial sewing machine 550W") is True
    assert is_valid_description("12345") is False
    assert is_valid_description("") is False


def test_classifier_inference_and_abstention():
    clf = PurchaseClassifier()
    res1 = clf.predict_one({"description": "Industrial sewing machine 550W", "ocr_confidence": 0.94})
    assert res1["predicted_category"] == "machinery_equipment"
    assert res1["ocr_confidence"] == 0.94
    assert isinstance(res1["confidence"], float)

    res_empty = clf.predict_one({"description": "1234", "ocr_confidence": 0.90})
    assert res_empty["predicted_category"] == "unknown_unclear"
    assert res_empty["abstained"] is True
    assert res_empty["review_required"] is True

    res_low_ocr = clf.predict_one({"description": "Cotton fabric rolls 100m", "ocr_confidence": 0.50})
    assert res_low_ocr["review_required"] is True
