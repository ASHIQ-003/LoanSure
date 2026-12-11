# LoanTrack Phase 9 — Performance & Concurrent Load Report

**Date:** 2026-12-11  
**Benchmark Script:** `ml/scripts/benchmark_load.py` (`ml/reports/phase9/load_benchmark.json`)  
**Hardware:** AMD Ryzen 7 7435HS, 16 GB RAM, RTX 3050 4 GB (CPU execution for PaddleOCR & MiniLM -> `0 MB` GPU VRAM required).

## Measured Startup & Concurrent Request Latency

| Workload | Concurrency | Successful | Wall Time (ms) | Avg Req Latency (ms) | Process RSS (MB) |
|---|---:|---:|---:|---:|---:|
| **Cold Start** (`lifespan` + MiniLM + SQLite) | — | — | `11192.81` | — | `1016.11` |
| `POST /v1/assessments` (Pre-extracted ML + DB) | `1` | `1 / 1` | `23.06` | `21.94` | `1016.11` |
| `POST /v1/assessments` | `2` | `2 / 2` | `41.01` | `38.11` | `1022.29` |
| `POST /v1/assessments` | `5` | `5 / 5` | `102.12` | `92.15` | `1043.74` |
| `POST /v1/assessments` | `10` | `10 / 10` | `193.63` | `167.84` | `1078.87` |
| `POST /v1/documents/analyze` (Bounded `OCR_SEMAPHORE=2`) | `1` | `1 / 1` | `5447.49` | `5445.82` | `1079.65` |
| `POST /v1/documents/analyze` (Bounded `OCR_SEMAPHORE=2`) | `2` | `2 / 2` | `5810.76` | `5798.62` | `1079.86` |

## Reliability Assessment
- `POST /v1/assessments` scales cleanly to `10` concurrent requests in `193.63 ms` total wall time (`~1.08 GB` RSS).
- `POST /v1/documents/analyze` is bounded by `OCR_SEMAPHORE = 2` so concurrent image uploads queue safely without exhausting the 16 GB RAM.
