# LoanTrack ML — Environment Setup Report

**Date:** 2026-12-11  
**OS:** Windows 11 (AMD Ryzen 7 7435HS, 16 GB RAM, NVIDIA GeForce RTX 3050 Laptop GPU 4 GB VRAM)  
**Global Python:** `3.14.5` (untouched)

## 1. Storage & Path Blocker (Honest Report)
- The brief requested creating `D:\LoanTrack_envs`, `D:\LoanTrack_cache`, `D:\LoanTrack_data`, and `D:\LoanTrack_logs`.
- **Observed Blocker:** Attempting to create directories at `D:\` failed with `UnauthorizedAccessException` (`Access to the path 'D:\LoanTrack_envs' is denied`). `icacls D:\` confirmed `BUILTIN\Users:(OI)(CI)(RX)` (read/execute only for non-admin users; `BUILTIN\Administrators` has Full Control).
- **Mitigation Applied:** Provisioned the two isolated Python 3.12.13 environments under `C:\LoanTrack_envs\` and cleaned the `uv` cache (`7.9 GiB` + `766 MiB`) after installation, leaving **11.64 GB free** on `C:\` for Priority 1 datasets and OCR benchmarks. Large multi-tens-of-GB datasets (`FATURA` full archive if >3 GB, `DocLayNet`, `TableBank`) remain deferred until `D:\` write access is granted.

## 2. Isolated Python 3.12 Environments

### Environment 1: `C:\LoanTrack_envs\loantrack-torch`
- **Python:** `3.12.13` (managed by `uv 0.11.28`)
- **PyTorch:** `torch==2.14.1+cu126`, `torchvision==0.29.1+cu126` (`torch.cuda.is_available() == True`, `NVIDIA GeForce RTX 3050 Laptop GPU`)
- **OCR & Vision/ML:** `easyocr==1.7.2`, `opencv-python-headless==5.1.0.95`, `imagehash==4.3.2`, `rapidfuzz==3.14.7`, `numpy==2.5.4`, `pandas==3.1.2`, `scikit-learn==1.10.0`, `pillow==13.0.0`, `datasets==5.2.0`, `huggingface-hub==2.7.0`, `psutil==7.2.2`
- **Frozen Manifest:** `ml/configs/env_torch_freeze.txt`

### Environment 2: `C:\LoanTrack_envs\loantrack-paddle`
- **Python:** `3.12.13` (managed by `uv 0.11.28`)
- **PaddlePaddle:** `paddlepaddle==3.2.0` (CPU wheel from `paddlepaddle.org.cn/packages/stable/cpu/`, chosen for stability and disk/VRAM safety on Windows)
- **PaddleOCR:** `paddleocr==3.8.0` (`paddlex==3.8.0`, `opencv-contrib-python==4.10.0.84`, `psutil==7.2.2`, `pillow==12.1.0`)
- **Frozen Manifest:** `ml/configs/env_paddle_freeze.txt`
