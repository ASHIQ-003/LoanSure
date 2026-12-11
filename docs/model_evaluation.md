# Model Evaluation Summary

All metrics below were measured on held-out or unseen splits; synthetic and public benchmarks do not substitute for real government-loan pilot validation.

- **Document Router (V4 RF):** `0.9703` Val Macro F1 (`n=75`), **`0.9410` Held-Out Macro F1** (`n=200`, `92.7 ms/doc`).
- **Invoice Table Extraction (V3 RF-Routed):** **`0.6515` complete-row accuracy** (`258/396`) and `0.9235` description F1 on `100` Indian GST test invoices (up from `0.4596` V1 and `0.5808` V2); **`0.3731`** description F1 on `WildReceipt` (`n=30`, eliminating the V2 blind-deskew regression).
- **Purchase Classification (MiniLM + LogReg V2):** **`0.6249` Macro F1** (`83.33%` top-2 accuracy) on `n=30` held-out test examples (vs `0.5204` V1).
- **Loan-Purpose Matching (Hybrid V2):** **`0.9143` Macro F1**, `1.0000` aligned precision, `0.0000` observed false-alignment rate on `12` hard unseen synthetic scenarios.
- **Duplicate Evidence Detection (Hybrid V1 under real re-run OCR noise):** **`0.9091` F1**, `1.0000` precision (`0%` FPR) across `36` pairs (`12` transformed positives + `24` hard negatives).
