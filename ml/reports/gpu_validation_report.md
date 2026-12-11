# LoanTrack ML — GPU & Memory Validation Report

**Date:** 2026-12-11  
**GPU:** NVIDIA GeForce RTX 3050 Laptop GPU (`4096 MiB` total VRAM, Driver `610.88`, CUDA UMD `13.3`)  
**Test Input:** `ml/data/test_invoice.png` (800×400 synthetic Indian GST invoice image, `batch_size=1`, warm-up excluded from timing)

## Sequential Engine Validation Results

| Engine | Environment | Device | Warmed Latency (ms) | Peak VRAM (MB) | Peak Process RAM (MB) | Key Observation on Test Invoice |
|---|---|---|---|---|---|---|
| **EasyOCR 1.7.2** | `loantrack-torch` | CUDA (`RTX 3050`) | `235.39` | `354.49` | `1160.75` | Fast GPU inference, but misread `Z5`→`25`, `001`→`OO1`, `Qty`→`Oty`, `40000.00`→`4000O.0O`. |
| **PaddleOCR 3.8.0 (PP-OCRv5)** | `loantrack-paddle` | CPU (`oneDNN v3.6.2`) | `825.00` | `0.00` (CPU) | `730.57` | Exact read of `29ABCDE1234F1Z5`, `INV-001`, `10/01/2026`, `Qty 1`, `40000.00`. |

## Safety Verification
- Both engines were executed in **separate processes** and **separate virtual environments**; GPU memory was never shared simultaneously.
- Peak GPU VRAM for EasyOCR (`354.49 MB`) fits comfortably within the ~2.9 GB free VRAM budget.
- PaddleOCR CPU mode uses `730.57 MB` RAM and `0 MB` VRAM, leaving the GPU completely free for downstream embedding/classification models if needed.
