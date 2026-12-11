# GitHub Release — Dataset & Model Licence Report

**Date:** 2026-12-11

## 1. Tracked Model Artefacts (`ml/models/`, all `< 1.2 MB`)
- `ml/models/v2/purchase_classifier/st_logreg_v2.joblib` (`17.2 KB`): Project-trained scikit-learn Logistic Regression weights.
- `ml/models/v4/document_router/rf_router.joblib` (`790 KB`): Project-trained scikit-learn Random Forest document router.
- `ml/models/v1_frozen/v1_manifest.json`, `duplicate_detection/best_duplicate_config.json`, `purpose_matching/best_matching_config.json`, `purchase_classifier/*`: Project-trained/configured artefacts.
- Large upstream pretrained weights (`PaddleOCR PP-OCRv5`, `all-MiniLM-L6-v2`) are **not** committed; they remain external in local caches and download reproducibly on demand.

## 2. Third-Party Datasets
- Raw third-party datasets (`ml/data/raw/`) are **excluded** via `.gitignore` and not redistributed.
- Manifests, attribution, and licences (`Divya52/indian-gst-invoices` CC BY 4.0, `SROIE` CC BY 4.0, `WildReceipt` academic) are documented in `ml/data/dataset_registry.csv` and `docs/dataset_documentation.md`.
