# Model Card — LoanTrack Purchase Category Classifier (`st_logreg_best`)

- **Model:** `sentence-transformers/all-MiniLM-L6-v2` (frozen CPU embeddings) + `sklearn.linear_model.LogisticRegression(C=5.0)`
- **Task:** Classify extracted invoice line-item descriptions into the 10-class configurable LoanTrack expense taxonomy (`ml/configs/taxonomy.yaml`), with abstention (`unknown_unclear`).
- **Training Data:** `150` grouped train records (`31` val, `30` test) from `LoanTrack_Custom_Synthetic`, `Divya52/indian-gst-invoices` (train), and `WildReceipt` (train).
- **Performance:** `0.6750` Val Macro F1, `0.5204` Test Macro F1, `0.8333` Test Top-2 Accuracy; `0.5994` Macro F1 (`0.80` Top-2) cross-source on Indian GST items.
- **Limitations:** Trained on a small (`211` unique items) predominantly synthetic + weakly-labelled dataset. Does **not** determine loan-purpose approval (handled in Phase 5). Requires human review when `abstained=True`, `confidence < 0.55`, or `ocr_confidence < 0.75`.
