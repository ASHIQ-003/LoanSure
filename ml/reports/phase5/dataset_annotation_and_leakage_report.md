# LoanTrack Phase 5 — Custom Matching Dataset & Leakage Audit

**Date:** 2026-12-11  
**Dataset:** `ml/data/annotations/purpose_matching/purpose_matching_dataset.csv` (`72` scenarios across `8` MSME business activities)  
**Human Review Queue:** `ml/data/annotations/purpose_matching/human_review_queue.csv`

## 1. Label & Activity Distribution
- **Labels:** `ALIGNED` (`37`), `POSSIBLY_ALIGNED` (`13`), `NOT_MATCHED_TO_PROVIDED_PLAN` (`12`), `INSUFFICIENT_INFORMATION` (`10`)
- **Activities:** Tailoring (`17`), Small grocery (`11`), Dairy (`10`), Repair workshop (`8`), Small food (`8`), Agriculture (`8`), Poultry (`7`), Digital signage/electronics (`3`)
- **Synthetic Disclosure:** All `72` scenarios are `is_synthetic=True`, `reviewer_status=SYNTHETIC_LABEL`. Real-world government-loan generalisation remains unvalidated until human-reviewed utilisation records are collected.

## 2. Leakage Control
- Split via `StratifiedGroupKFold(n_splits=6, shuffle=True, random_state=42)` grouped by `template_group`: `train=48`, `val=12`, `test=12`.
- Thresholds (`aligned_sim`, `possibly_aligned_sim`) were tuned **strictly on `val` (`n=12`)**; `test` (`n=12`) was used once for final evaluation.
