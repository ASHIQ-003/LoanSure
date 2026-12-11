# LoanTrack Phase 13 — Document-Type Generalisation & Pilot Readiness

**Date:** 2026-12-11

## 1. Cross-Document Generalisation
- The Phase 13 `RandomForest` router generalized from `250` training/validation documents (`0.9703` Val Macro F1) to **`200` held-out & unseen documents (`0.9410` Macro F1)**, including `70` brand-new `WildReceipt` images (`wild_30..wild_99`) never used in Phases 11–12.
- All `5` evaluated document types achieved `89.5%–100.0%` per-class recall on held-out/unseen data.

## 2. Remaining Limitations & Pilot Data Priority
- `HANDWRITTEN_DOCUMENT` and `UNKNOWN_DOCUMENT` remain rule-routed/limitation-flagged until real handwritten and unreadable field samples are collected.
- **Zero real government-loan `HUMAN_REVIEWED` beneficiary invoices exist yet.** Collecting anonymised, permissioned pilot invoices and approved project plans from a lending/channel partner remains the highest strategic priority before production deployment.
