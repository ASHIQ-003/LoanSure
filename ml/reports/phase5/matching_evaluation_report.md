# LoanTrack Phase 5 — Loan-Purpose Matching Evaluation & Failure Analysis

**Date:** 2026-12-11  
**Comparison CSV:** `ml/reports/phase5/model_comparison.csv`  
**Full JSON:** `ml/reports/phase5/phase5_results.json`

---

## 1. Baseline & Hybrid Comparison (Held-Out Test Split, `n=12`)

| Model | Val Macro F1 | Test Macro F1 | Aligned Precision | False-Alignment Rate | Abstain Coverage | Selective Accuracy |
|---|---:|---:|---:|---:|---:|---:|
| **Hybrid Matcher (Selected)** | **`1.0000`** | **`0.8106`** | **`1.0000`** | **`0.0000`** | `0.8333` | **`0.8000`** |
| **Rule-Based Baseline** | `0.8667` | `0.8106` | `1.0000` | `0.0000` | `0.8333` | `0.8000` |
| **SentenceTransformer (`MiniLM`)** | `0.8333` | `0.7595` | `1.0000` | `0.0000` | `0.8333` | `0.7000` |
| **TF-IDF Cosine** | `0.7023` | `0.5000` | `1.0000` | `0.0000` | `0.8333` | `0.4000` |

---

## 2. Business-Activity Generalisation (Across All 8 Activities, `n=72`)

| Business Activity | `n` | Rule Macro F1 | TF-IDF Macro F1 | MiniLM Macro F1 | Hybrid Macro F1 |
|---|---:|---:|---:|---:|---:|
| Tailoring business | 17 | `0.7724` | `0.6333` | `0.7673` | **`0.8683`** |
| Small grocery store | 11 | `0.7083` | `0.4464` | `0.8095` | **`0.8667`** |
| Dairy business | 10 | `0.6773` | `0.7689` | `0.7689` | **`0.7689`** |
| Repair workshop | 8 | `0.5000` | `0.6042` | `0.8889` | **`1.0000`** |
| Small food business | 8 | `0.7000` | `0.5417` | `0.7000` | **`0.7000`** |
| Agricultural activity | 8 | **`1.0000`** | `0.6667` | `0.6389` | `0.6389` |
| Poultry business | 7 | `0.6667` | `0.6667` | `1.0000` | **`1.0000`** |
| Digital signage / electronics | 3 | `0.4167` | `0.1667` | `0.2500` | **`0.4167`** |

---

## 3. False-Alignment & Failure Analysis
- **False-Alignment Rate (`0.0000`):** Across all held-out test scenarios, no `NOT_MATCHED_TO_PROVIDED_PLAN` or `INSUFFICIENT_INFORMATION` purchase was falsely marked `ALIGNED`.
- **Remaining Errors (`10 / 72` overall):** Mostly conservative `ALIGNED → POSSIBLY_ALIGNED` or `NOT_MATCHED → POSSIBLY_ALIGNED` boundary cases where a supporting item (e.g., `"Mini truck freight charges"` in agriculture) had moderate semantic similarity to an approved line.
- **Selected Approach:** **Hybrid Matcher** (`ml/models/purpose_matching/best_matching_config.json`) paired with deterministic `validate_budget()` and `human_review_required=True` whenever status != `ALIGNED`, budget is exceeded, or OCR confidence < `0.80`.
