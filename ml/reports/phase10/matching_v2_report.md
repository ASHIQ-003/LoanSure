# LoanTrack Phase 10 — Matching V2 Evaluation Report

**Date:** 2026-12-11  
**Comparison CSV:** `ml/reports/phase10/matching_v2_comparison.csv`

## Harder Unseen V2 Scenarios (`n=12`: valid synonyms, cross-business traps, incomplete plans, low-OCR, supporting costs)

| Model | Macro F1 | Aligned Precision | False-Alignment Rate | Abstain Coverage | Selective Accuracy |
|---|---:|---:|---:|---:|---:|
| **Hybrid Matcher (Selected)** | **`0.9143`** | **`1.0000`** | **`0.0000`** | `0.7500` | **`0.8889`** |
| **Rule-Based Baseline** | `0.6000` | `1.0000` | `0.0000` | `0.7500` | `0.5556` |
| **SentenceTransformer (`MiniLM`)** | `0.5089` | `0.0000` | `0.0000` | `0.7500` | `0.4444` |
| **TF-IDF Cosine** | `0.3154` | `0.0000` | `0.0000` | `0.8333` | `0.3000` |

## Key Finding
- On harder unseen scenarios, **Hybrid Matcher (`0.9143` Macro F1, `0.8889` selective accuracy, `0%` false-alignment rate)** decisively outperformed Rule-Based (`0.6000`), MiniLM alone (`0.5089`), and TF-IDF (`0.3154`).
