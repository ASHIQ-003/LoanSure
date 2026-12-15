"""Unit tests for GSTIN verification service and Gold Annotation pilot training script."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from ml.scripts.train_from_gold_annotations import train_and_evaluate
from ml.src.api.services.gstin_service import _compute_checksum, verify_gstin


def test_gstin_offline_and_live_lookup(monkeypatch):
    base = "33AABCU9603R1Z"
    valid_tn = base + _compute_checksum(base)

    # Offline fallback
    monkeypatch.delenv("GSTN_API_URL", raising=False)
    monkeypatch.delenv("GSTN_API_KEY", raising=False)
    res = verify_gstin(valid_tn)
    assert res["valid_format"] is True
    assert res["valid_checksum"] is True
    assert res["is_tamil_nadu"] is True
    assert res["live_lookup"] is False
    assert res["status"] == "OFFLINE_FORMAT_VERIFIED"

    # Invalid format
    bad = verify_gstin("BAD123")
    assert bad["status"] == "INVALID_FORMAT"

    # Mocked live lookup
    monkeypatch.setenv("GSTN_API_URL", "https://gsp.example.test/gstin")
    monkeypatch.setenv("GSTN_API_KEY", "test-key")
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"tradeNam": "Madurai Sewing Works", "sts": "Active"}
    with patch("ml.src.api.services.gstin_service.httpx.get", return_value=mock_resp):
        live = verify_gstin(valid_tn)
        assert live["live_lookup"] is True
        assert live["status"] == "LIVE_VERIFIED"
        assert live["taxpayer"]["sts"] == "Active"


def test_train_from_gold_annotations_pilot(tmp_path: Path):
    records = [
        {"purchase_description": "Industrial sewing machine Juki", "adjudicated_category": "machinery_equipment", "adjudication_status": "ADJUDICATED", "is_synthetic_demo": False},
        {"purchase_description": "Overlock stitching motor 4-thread", "adjudicated_category": "machinery_equipment", "adjudication_status": "ADJUDICATED", "is_synthetic_demo": False},
        {"purchase_description": "Cotton fabric rolls 100m", "adjudicated_category": "raw_materials_inventory", "adjudication_status": "ADJUDICATED", "is_synthetic_demo": False},
        {"purchase_description": "Polyester thread cones bulk", "adjudicated_category": "raw_materials_inventory", "adjudication_status": "ADJUDICATED", "is_synthetic_demo": False},
        {"purchase_description": "Synthetic demo item", "adjudicated_category": "machinery_equipment", "adjudication_status": "ADJUDICATED", "is_synthetic_demo": True},
    ]
    in_path = tmp_path / "gold.json"
    in_path.write_text(json.dumps({"records": records}), encoding="utf-8")

    out_dir = tmp_path / "model_out"
    res = train_and_evaluate(in_path, out_dir, include_synthetic=False)
    assert Path(res["model_path"]).exists()
    assert Path(res["metrics_path"]).exists()
    assert res["metrics"]["samples"] == 4
    assert res["metrics"]["include_synthetic"] is False
