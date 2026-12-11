# LoanTrack Phase 4 — Leakage Audit Report

**Date:** 2026-12-11  
**Splitting Strategy:** `StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=42)` grouped by `family_group` (e.g., all sewing machine variants share `sewing_machine`, all weighing scales share `weighing_scale`).

## Split Sizes & Zero-Leakage Verification
- **Train:** `150` records (`71.1%`)
- **Validation:** `31` records (`14.7%`)
- **Test:** `30` records (`14.2%`)
- **`normalised_description` overlap:** Train∩Val = `0`, Train∩Test = `0`, Val∩Test = `0`
- **`family_group` overlap:** Train∩Val = `0`, Train∩Test = `0`, Val∩Test = `0`

**Conclusion:** Held-out validation and test splits evaluate generalization to **unseen product families**, not memorized variants.
