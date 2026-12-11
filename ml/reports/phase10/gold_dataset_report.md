# LoanTrack Phase 10 — Gold Dataset Report

**Date:** 2026-12-11

- **Classification V2 Dataset (`ml/data/annotations/purchase_classification/purchase_classification_v2.csv`):**
  - Audited V1 (`211` records) and `human_review_queue.csv` (`76` rows).
  - Corrected `5` verifiable `WildReceipt` weak-label errors (`chunkchicken`, `saltedpeanuts`, `cheesefries`, `icedcoffee`, `chocchipcookie` -> `raw_materials_inventory`, marked `REVIEWED_WEAK_LABEL_CLEANED`, never `HUMAN_REVIEWED`) and added `24` diverse MSME items strictly to `train` (`train_n=174`, `val_n=31`, `test_n=30` untouched).
- **Shortage Disclosure:** Real-world `HUMAN_REVIEWED` government-loan invoice records remain at `0`; V2 improvements reflect cleaner weak labels and expanded synthetic training diversity, not real-world certification.
