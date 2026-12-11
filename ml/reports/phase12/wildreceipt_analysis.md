# LoanTrack Phase 12 — WildReceipt Folded-Receipt Analysis

**Date:** 2026-12-11  
**Dev Script:** `ml/scripts/phase12/eval_wildreceipt_dev.py` (`train.txt`, `n=20`, `133` GT items; `test.txt` untouched)  
**Dev Results JSON:** `ml/reports/phase12/wildreceipt_dev_results.json`  
**Held-Out Sample (`n=30`, `190` GT items):** `ml/reports/phase12/v1_v2_v3_comparison.csv`

## 1. Dev Experiment (`train.txt`, `n=20`)
| Variant | Desc Precision | Desc Recall | Desc F1 | Warped Count | Avg Latency (ms/doc) |
|---|---:|---:|---:|---:|---:|
| **`A_original`** | `0.3058` | `0.2782` | `0.2913` (`37/133`) | `0` | `1911.3` |
| **`B_deskew_only`** | `0.3248` | `0.2857` | `0.3040` (`38/133`) | `0` | `2166.2` |
| **`C_perspective_only`** | `0.3058` | `0.2782` | `0.2913` (`37/133`) | `0` | `1908.2` |

## 2. Held-Out Comparison (`test.txt` sample, `n=30`, `190` GT items)
- `V1_baseline` (original): `desc_f1 = 0.3731` (`61/190`)
- `V2_deskew_only`: `desc_f1 = 0.3395` (`55/190`)
- `V3_routed_table`: `desc_f1 = 0.3323` (`54/190`)

## 3. Why Folded Receipts Remain Difficult
1. **Non-planar folds & curved baselines:** Global affine rotation (`deskew_image`) cannot flatten creased/curved receipts; straightening one fold tilts another.
2. **Conservative 4-corner guard (`warped_count=0`):** Street-scene backgrounds and cropped receipt borders lack clean 4-corner document contours covering `>= 30%` area, so `four_point_perspective_warp` safely preserves the original image rather than cropping text.
3. **Router aspect-ratio gap:** `23/30` WildReceipt test images had `aspect < 1.85` and were routed to `flat_scan`/`structured_photo` instead of `folded_mobile_receipt`. Separating non-GST folded receipts by layout/background clutter rather than aspect ratio alone is the next improvement needed.
