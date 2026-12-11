# LoanTrack Phase 15 — Performance & Concurrency Report

**Date:** 2026-12-11  
**Benchmark Script:** `ml/scripts/phase15/perf_bench.py`  
**Raw Results:** `reports/phase15/perf_results.json`  
**Hardware:** AMD Ryzen 7 7435HS, 16 GB RAM, RTX 3050 4 GB (PaddleOCR running on CPU, bounded by `OCR_SEMAPHORE=2`)

| Operation | Measured Result |
|---|---|
| **Backend Cold Start** | `12.006 s` |
| **Warm `/health`** | `6.52 ms` |
| **Single OCR Upload (`POST /v1/documents/analyze`)** | `6,046.89 ms` (`200`) |
| **2 Concurrent OCR Uploads** | `6,306.21 ms` total (`2/2` `200`) |
| **10 Concurrent Assessment Requests (`POST /v1/assessments`)** | `585.51 ms` total (`10/10` `200`) |
| **SQLite List Query (`GET /v1/assessments?limit=50`)** | `25.10 ms` |

**Caveat:** These are local single-machine measurements on 16 GB RAM and do not represent large-scale concurrent government production throughput.
