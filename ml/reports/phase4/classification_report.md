# LoanTrack Phase 4 — Purchase Classification Evaluation & Error Analysis

**Date:** 2026-12-11  
**Results CSV:** `ml/reports/phase4/model_comparison.csv`  
**Full JSON:** `ml/reports/phase4/phase4_results.json`

---

## 1. Model Comparison on Grouped Held-Out Test Split (`n=30` unseen product families)

| Model | Val Macro F1 | Test Acc | Test Macro F1 | Test Top-2 Acc | Test Unknown F1 | Abstain Coverage | Abstain Precision | Latency (ms/item) | Size (MB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **SentenceTransformer (`all-MiniLM-L6-v2`) + LogReg** | **`0.6750`** | **`0.5333`** | **`0.5204`** | **`0.8333`** | **`0.4444`** | `0.8333` | **`0.5600`** | `1.2868` | `0.0165` (+80MB embedder) |
| **TF-IDF + Linear SVM (Calibrated)** | `0.6633` | `0.4333` | `0.3092` | `0.5333` | `0.4000` | `0.9333` | `0.4286` | `0.1223` | `1.1034` |
| **TF-IDF + Logistic Regression** | `0.6667` | `0.4333` | `0.2692` | `0.5333` | `0.3333` | `0.9000` | `0.4074` | **`0.0481`** | `0.4172` |
| **TF-IDF + Complement NB** | `0.6057` | `0.3333` | `0.2544` | `0.5667` | `0.4000` | `0.3667` | `0.3636` | `0.0679` | `0.9442` |

---

## 2. Cross-Source Generalization (Trained ONLY on `LoanTrack_Custom_Synthetic`, `n=151`)

| Unseen Target Source | Model | Accuracy | Macro F1 | Weighted F1 | Top-2 Acc |
|---|---|---:|---:|---:|---:|
| **Indian GST Unique Items (`n=25`)** | **SentenceTransformer + LogReg** | **`0.6400`** | **`0.5994`** | **`0.6354`** | **`0.8000`** |
| **Indian GST Unique Items (`n=25`)** | TF-IDF + LogReg | `0.5600` | `0.5254` | `0.5159` | `0.6800` |
| **Indian GST Unique Items (`n=25`)** | TF-IDF + Linear SVM | `0.5200` | `0.4535` | `0.4743` | `0.6000` |
| **WildReceipt Items (`n=35`)** | **SentenceTransformer + LogReg** | **`0.4857`** | **`0.3175`** | **`0.4966`** | **`0.8000`** |
| **WildReceipt Items (`n=35`)** | TF-IDF + LogReg | `0.2286` | `0.0889` | `0.1905` | `0.4000` |
| **WildReceipt Items (`n=35`)** | TF-IDF + Linear SVM | `0.2000` | `0.0541` | `0.1622` | `0.4571` |

---

## 3. Key Findings & Error Analysis
1. **Why Sentence Embeddings Beat TF-IDF (~2× Macro F1 on Test):** Under strict `family_group` grouping, held-out test items contain unseen product names (e.g., `milk cream separator 100 lph`, `hydraulic two-wheeler lift ramp`, `knapsack battery sprayer 16 l`). TF-IDF fails on out-of-vocabulary nouns, whereas `all-MiniLM-L6-v2` semantic embeddings achieve **`0.5204` Macro F1** and **`83.33%` Top-2 accuracy**.
2. **WildReceipt Weak-Label Noise Identified:** `WildReceipt` uppercase concatenated strings like `CHUNKCHICKEN` and `SALTEDPEANUTS` were flagged as `unknown_unclear` by the regex heuristic, whereas the classifier correctly predicted `raw_materials_inventory` (`0.62` conf). These are queued in `human_review_queue.csv`.
3. **Class Imbalance & Dataset Size:** `211` unique records across 10 classes means `test` has only `30` items (~2–5 per class). Expanding human-reviewed annotations (via `human_review_queue.csv`) is the highest-leverage next step before fine-tuning any neural encoder.
4. **Selected Model:** **`SentenceTransformer (all-MiniLM-L6-v2) + LogisticRegression`** (`C=5.0`, `1.29 ms/item` CPU, `944.55 MB` peak RAM, `0 MB` VRAM).
