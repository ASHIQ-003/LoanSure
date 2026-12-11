# LoanTrack Phase 10 — Cross-Domain Evaluation Summary

**Date:** 2026-12-11

1. **OCR & Extraction Cross-Source (`n=300`):**
   - `Divya52/indian-gst-invoices`: Grand Total F1 `0.9746`, Line-item Desc F1 `0.8753` (`100%` on `clean` subset, `66.7%` line-item count on `photo` subset).
   - `ICDAR2019-SROIE`: Date F1 `0.9436`, Vendor F1 `0.7900`, Grand Total F1 `0.5102`.
   - `WildReceipt`: Date F1 `0.9412`, Grand Total F1 `0.6914`, Line-item Desc F1 `0.3991`.
2. **Purchase Classification Cross-Source (Trained ONLY on `LoanTrack_Custom_Synthetic`):**
   - Unseen `Indian GST` items (`n=25`): MiniLM + LogReg `0.5994` Macro F1 (`0.8000` Top-2).
   - Unseen `WildReceipt` items (`n=35`): MiniLM + LogReg `0.3175` Macro F1 (`0.8000` Top-2).
3. **Purpose Matching Cross-Activity (`n=72` + `12` hard V2):**
   - Hybrid Matcher achieved `0.9143` Macro F1 on the 12 harder unseen scenarios with `0%` false-alignment rate.
4. **Data Gap:** Regional Indian languages (`Hindi`, `Tamil`, `Kannada`) and genuine `HUMAN_REVIEWED` government-loan invoices remain unbenchmarked and are the top priority for real-world pilot collection.
