# LoanTrack Judge Q&A Sheet

- **Q: Does LoanTrack automatically reject loans or accuse beneficiaries of fraud?**  
  **A:** No. `allow_auto_verify`, `allow_auto_reject`, and `allow_auto_fraud_label` are strictly `false`. ML outputs are explainable triage signals (`PRIORITY_1`–`3`), and final decisions always require an authorised human official.

- **Q: Why not use one OCR/preprocessing pipeline for everything?**  
  **A:** Blindly deskewing folded receipts (`WildReceipt`) degraded extraction (`0.3731` -> `0.3395`). Our Random Forest Document Router (`0.9410` held-out Macro F1) routes tilted invoice photos to deskewing while preserving clean digital invoices and folded receipts.

- **Q: How do you prevent two legitimate bills from the same shop being flagged as duplicates?**  
  **A:** Our Hybrid Duplicate Detector includes an `invoice_number_conflict` guard so visual template similarity alone never triggers a false duplicate when invoice numbers differ (`0%` observed FPR on 24 hard negatives).

- **Q: Is LoanTrack validated on real government-loan records yet?**  
  **A:** Not yet. Current benchmarks use public datasets (`Divya52/indian-gst-invoices`, `SROIE`, `WildReceipt`) and synthetic scenarios. Our Gold Annotation UI and Phase 16 pilot protocol are built specifically to collect permissioned, redacted `HUMAN_REVIEWED` pilot records next.
