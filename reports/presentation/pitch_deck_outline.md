# LoanTrack Pitch Deck Outline (Aligned to Judging Criteria)

1. **Slide 1 — The Problem (Why Disbursement ≠ Utilisation):** Recording ₹2,00,000 disbursed for a tailoring business does not verify what was bought. Manual invoice checks are slow and miss duplicates.
2. **Slide 2 — What LoanTrack Is (Innovation — 10%):** Evidence-based post-disbursement verification, NOT credit scoring or automated fraud accusation. Final decisions always remain with human officials.
3. **Slide 3 — End-to-End ML Pipeline (Technical Complexity — 20%):**
   - `RF Document Router` (`0.9410` held-out Macro F1) -> `V2 Deskew` + `PaddleOCR PP-OCRv5` -> `V3 Table Intelligence` (`0.6515` complete-row accuracy on Indian GST, up from `0.4596` V1) -> `MiniLM V2` Classifier -> `Hybrid Matcher V2` (`0.0000` observed false-alignment rate) -> `Hybrid Duplicate Detector` -> `Explainable Review Engine`.
4. **Slide 4 — Google Cloud Architecture (Technical Complexity + GCP Bonus):** Cloud Run (`loantrack-web` + `loantrack-api`), Cloud SQL PostgreSQL, Cloud Storage, Secret Manager, and Cloud Logging.
5. **Slide 5 — Role-Based User Experience (UX — 20%):** Beneficiary mobile upload & non-accusatory feedback (`DEMO-BEN-001`), Official side-by-side verification (`OFF-101`), Senior Adjudicator gold annotation queue (`ADJ-201`).
6. **Slide 6 — Live 5-Minute Demo (Functionality — 40%):** Upload invoice -> extract -> classify -> match approved plan -> check duplicates -> official decision -> audit trail.
7. **Slide 7 — Honest Limitations & Pilot Roadmap (Presentation — 10%):** Zero real government-loan `HUMAN_REVIEWED` records yet; `reports/phase16/` defines the permissioned pilot protocol.
