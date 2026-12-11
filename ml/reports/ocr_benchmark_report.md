# LoanTrack ML — Phase 2 OCR Benchmark Report & Engine Selection

**Date:** 2026-12-11  
**Benchmark Set:** `ml/data/interim/ocr_bench_300.jsonl` (**300 held-out test documents**: 100 `Divya52/indian-gst-invoices`, 100 `jsdnrs/ICDAR2019-SROIE`, 100 `WildReceipt`)  
**Execution Protocol:** Isolated Python 3.12 environments (`loantrack-paddle` and `loantrack-torch`), `batch_size=1`, 3 warm-up runs excluded from timing, sequential execution (never co-resident in GPU/RAM).

---

## 1. Overall Benchmark Comparison (300 Held-Out Documents)

| Metric | PaddleOCR PP-OCRv5 Mobile (CPU) | PaddleOCR PP-OCRv4 Mobile (CPU) | EasyOCR 1.7.2 (CUDA GPU) |
|---|---:|---:|---:|
| **Failures** | `0 / 300` | `0 / 300` | `0 / 300` |
| **CER (SROIE 100)** | **`0.3833`** | `0.4031` | `0.4451` |
| **WER (SROIE 100)** | **`0.5637`** | `0.6994` | `0.7664` |
| **Invoice Number Recall** | **`0.9600`** | `0.9500` | `0.8000` |
| **Invoice Date Accuracy** | **`0.6848`** | `0.4928` | `0.6087` |
| **Invoice Total Accuracy** | **`0.4897`** | `0.4384` | `0.2534` |
| **Vendor Extraction Accuracy** | **`0.7200`** | `0.6067` | `0.6367` |
| **Average Latency (ms)** | `2648.88` | `2750.66` | **`1459.09`** |
| **Median Latency (ms)** | `2542.08` | `2642.99` | **`1335.68`** |
| **P95 Latency (ms)** | `4475.81` | `4726.93` | **`2971.84`** |
| **Throughput (docs/min)** | `22.65` | `21.81` | **`41.12`** |
| **Peak Process RAM (MB)** | **`1250.43`** | `1265.45` | `6108.99` |
| **Peak Engine VRAM (MB)** | **`0.00` (CPU)** | **`0.00` (CPU)** | `3760.86` (CUDA OOM warning) |

---

## 2. Per-Dataset Breakdown

| Dataset | Engine | Mean Latency (ms) | CER | WER | Total Acc | Date Acc |
|---|---|---:|---:|---:|---:|---:|
| `Divya52/indian-gst-invoices` (`n=100`) | **PaddleOCR PP-OCRv5 Mobile (CPU)** | `3193.87` | N/A | N/A | **`0.520`** | **`0.560`** |
| `Divya52/indian-gst-invoices` (`n=100`) | EasyOCR 1.7.2 (GPU) | `1757.90` | N/A | N/A | `0.310` | `0.490` |
| `jsdnrs/ICDAR2019-SROIE` (`n=100`) | **PaddleOCR PP-OCRv5 Mobile (CPU)** | `2780.99` | **`0.3833`** | **`0.5637`** | **`0.450`** | **`0.870`** |
| `jsdnrs/ICDAR2019-SROIE` (`n=100`) | EasyOCR 1.7.2 (GPU) | `1573.25` | `0.4451` | `0.7664` | `0.250` | `0.820` |
| `WildReceipt` (`n=100`) | **PaddleOCR PP-OCRv5 Mobile (CPU)** | `1971.79` | N/A | N/A | **`0.500`** | **`0.605`** |
| `WildReceipt` (`n=100`) | EasyOCR 1.7.2 (GPU) | `1046.11` | N/A | N/A | `0.196` | `0.487` |

*(Note: CER/WER is reported only on `SROIE`, which provides complete word-level transcripts; `indian-gst-invoices` and `WildReceipt` are evaluated on field extraction accuracy.)*

---

## 3. Part G — Final Decision & Justification

- **Best PaddleOCR Configuration:** `PP-OCRv5_mobile_det` + `en_PP-OCRv5_mobile_rec` (CPU, `oneDNN v3.6.2`, `use_doc_orientation_classify=False`, `use_doc_unwarping=False`). It outperformed `PP-OCRv4_mobile` across every accuracy metric (`CER 0.3833 vs 0.4031`, `WER 0.5637 vs 0.6994`, `Date 0.6848 vs 0.4928`, `Total 0.4897 vs 0.4384`) while also being slightly faster (`2542 ms` vs `2643 ms` median).
- **Best EasyOCR Configuration:** `easyocr.Reader(['en'], gpu=True)` (`1335.68 ms` median latency), though it suffered a CUDA OOM allocation warning (`3760.86 MB` / `4096 MB` VRAM) and `6.1 GB` RAM peak on high-resolution images.
- **Best Overall OCR Engine for LoanTrack Hardware:** **PaddleOCR PP-OCRv5 Mobile (CPU)**.
  - **Accuracy:** Beats EasyOCR on every single accuracy metric (nearly **2× higher** total extraction accuracy `0.4897 vs 0.2534`, **+20.3% better WER** `0.5637 vs 0.7664`, **96% invoice number recall**).
  - **Hardware Safety:** Uses **`0 MB` VRAM** and only **`1.25 GB` RAM**, avoiding the 4 GB RTX 3050 VRAM ceiling and leaving the GPU free for downstream sentence-transformer embeddings (`all-MiniLM-L6-v2`).
  - **Throughput:** `22.65 docs/min` (~2.5s median per document) is practical for asynchronous verification queues.
- **CPU vs GPU Recommendation:** **CPU inference with PaddleOCR PP-OCRv5 Mobile** is more practical and reliable on the 4 GB RTX 3050 laptop than EasyOCR GPU, which nearly exhausted VRAM (`3891 / 4096 MB` system VRAM).
- **Indian-Language Readiness:** Not yet benchmarked in this English-only run (`Divya52/indian-gst-invoices` `regional` 40-image Hindi/Kannada split and `hyperbots-inc/synthetic-hindi-business-documents` should be benchmarked in a dedicated multilingual pass with `lang="hi"` / Devanagari models).
- **Model Carried Forward to Phase 3 (Invoice Extraction):** **PaddleOCR PP-OCRv5 Mobile (CPU)**, caching both recognized text **and** bounding-box coordinates to disk.
