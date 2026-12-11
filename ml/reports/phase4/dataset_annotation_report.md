# LoanTrack Phase 4 — Dataset Annotation & Distribution Report

**Date:** 2026-12-11  
**Dataset Path:** `ml/data/annotations/purchase_classification/purchase_classification_dataset.csv`  
**Human Review Queue:** `ml/data/annotations/purchase_classification/human_review_queue.csv` (`76` rows)

## 1. Source Breakdown (Zero Phase 3 Test Data Used)
- **Total Unique Deduplicated Records:** `211`
  - `LoanTrack_Custom_Synthetic`: `151` (`is_synthetic=True`, `reviewer_status=SYNTHETIC_LABEL`) — curated across 8+ MSME activities (tailoring, grocery, dairy, poultry, repair workshop, food, agriculture, carpentry).
  - `WildReceipt (train)`: `35` (`is_synthetic=False`, `reviewer_status=WEAK_LABEL`) — unambiguous food/grocery stock + cryptic uppercase POS codes.
  - `Divya52/indian-gst-invoices (train)`: `25` (`is_synthetic=True`, `reviewer_status=WEAK_LABEL`) — all 25 unique `(description, hsn_sac)` items from the 1,613-doc train split (deduplicated from 6,075 raw rows to prevent repetition leakage).

## 2. Class Distribution (10-Class Configurable Taxonomy)
| Category | Count |
|---|---:|
| `raw_materials_inventory` | 53 |
| `unknown_unclear` | 34 |
| `machinery_equipment` | 32 |
| `tools_accessories` | 19 |
| `furniture_fixtures` | 18 |
| `other_approved_expenses` | 12 |
| `repairs_maintenance` | 12 |
| `transportation_logistics` | 11 |
| `marketing_services` | 10 |
| `rent_utilities` | 10 |
