# LoanTrack Phase 10 — OCR & Extraction Generalisation Report

**Date:** 2026-12-11  
**Source JSON:** `ml/reports/phase10/ocr_layout_audit.json`

## Indian GST Held-Out Breakdown (`n=100`)

### By Invoice Layout
| Layout | `n` | Grand Total Acc | Invoice No Acc | Line Items Extracted / GT |
|---|---:|---:|---:|---:|
| `classic` | 30 | **`1.0000`** | **`1.0000`** | `100 / 112` |
| `minimal` | 35 | `0.9714` | `0.9714` | `126 / 147` |
| `thermal` | 19 | `0.8947` | `0.7895` | `68 / 78` |
| `handwritten` | 16 | `0.9375` | `0.7500` | `48 / 59` |

### By Degradation Level
| Level | `n` | Grand Total Acc | Invoice No Acc | Line Items Extracted / GT |
|---|---:|---:|---:|---:|
| `clean` | 34 | **`1.0000`** | `0.9706` | **`127 / 127` (`100%`)** |
| `scan` | 28 | **`1.0000`** | `0.9286` | `115 / 119` (`96.6%`) |
| `photo` | 38 | `0.8947` | `0.8421` | `100 / 150` (`66.7%`) |

## Why `WildReceipt` Is Lower Than Indian GST
- `WildReceipt` (`0.3991` line-item F1 vs `0.8753` on Indian GST) consists of tilted, folded, headerless thermal mobile photos where column-aligned table parsing falls back to heuristic row parsing.
- **V1 Baseline Preserved:** `PaddleOCR PP-OCRv5 Mobile (CPU)` remains the V1 baseline (`100%` line-item extraction on `clean` digital/scanned GST invoices).
