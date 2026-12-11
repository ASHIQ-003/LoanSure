# LoanTrack Phase 16 — Known Evidence Gaps

**Date:** 2026-12-11

1. **Zero Real Government-Loan `HUMAN_REVIEWED` Invoices:** All ML metrics so far come from public datasets (`Divya52/indian-gst-invoices`, `SROIE`, `WildReceipt`) and synthetic scenarios.
2. **Handwritten & Vernacular Bills:** Regional-language and handwritten kachcha bills are not yet validated at scale.
3. **Folded Receipt Extraction:** `WildReceipt` complete-row accuracy remains `32.11%` (preserved safely at V1 baseline by the RF router).
4. **Real-World Duplicate & Purpose-Matching Prevalence:** Actual false-alignment and duplicate rates in field lending operations are unmeasured until pilot data is annotated.
5. **Unconducted Stakeholder Interviews:** Interview guides are ready (`reports/phase16/stakeholder_interview_guides.md`), but zero interviews have been conducted yet.
6. **Baseline Manual Review Timing:** No paired time-motion comparison against existing manual institutional review has been measured yet.
