# LoanTrack ML — Dataset Download Report (Phase D)

**Date:** 2026-12-11  
**Destination:** `C:\LoanTrack_data\raw` (redirected from `D:\` due to non-admin `RX` permission on `D:\` root)  
**Remaining Free Space on `C:\` after download:** `4.12 GB`

## Downloaded Priority 1 Datasets

| Dataset | Source | Licence | Status | Records / Size | Notes |
|---|---|---|---|---|---|
| **Indian GST Invoices** | `Divya52/indian-gst-invoices` (HF) | `CC BY 4.0` | **DOWNLOADED** | `synthetic` (2,000), `injection` (24), `regional` (40) | Fixed `train/val/test` splits preserved (`1,613 / 190 / 197`). |
| **ICDAR 2019 SROIE** | `jsdnrs/ICDAR2019-SROIE` (HF) | `CC BY 4.0` | **DOWNLOADED** | `train` (626), `test` (361) = 987 total | Real scanned receipts with `words`, `bboxes`, and `entities`. |
| **WildReceipt** | `OpenMMLab / FindIt-AI` (`wildreceipt.tar`) | `Apache 2.0` | **DOWNLOADED** | `176.74 MB` (`SHA-256: f47646e1...532bd`) | Real mobile-photographed receipts (`train.txt` + `test.txt` 472 docs). |
| **Indian HSN Chapters** | `frontlook-admin/HSN-Code-Classifier` | Open-source | **DOWNLOADED** | `44,978 bytes` (`HSNChapters.json`) | Auxiliary tax/product metadata (not a substitute for LoanTrack taxonomy). |
| **CORD v2** | `naver-clova-ix/cord-v2` (HF) | `CC BY 4.0` | **FAILED** | `800 train / 100 val` generated; `test` split generation failed | Retry after freeing HF cache or switching to `D:\` storage. |
| **FATURA** | `zenodo.org/records/10371464` | `CC BY 4.0` | **DEFERRED** | 10,000 synthetic (50 templates) | Deferred to avoid exhausting remaining `4.12 GB` on `C:\`. |
