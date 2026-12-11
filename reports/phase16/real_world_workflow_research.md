# LoanTrack Phase 16 — Real-World Loan Utilisation Workflow Research

**Date:** 2026-12-11  
**Status:** Pre-pilot research framework. **No institutional partnership, scheme endorsement, or field interviews have occurred yet.**

## 1. Operational Roles to Verify with Partner Institution
Because government-linked and institutional MSME/livelihood loan schemes vary widely, the following operational responsibilities must be confirmed directly with the partner institution before pilot launch:

| Workflow Stage | Questions / Roles to Confirm |
|---|---|
| **Loan Sanctioning** | Which authority approves the project plan and expense-line budget (bank branch, NBFC credit committee, or nodal government agency)? |
| **Fund Disbursement** | Is disbursement lump-sum, tranche-based, or vendor-direct? Are subsequent tranches gated on utilisation certificates? |
| **Utilisation Evidence Submission** | What documents are accepted (GST invoices, kachcha/cash receipts, geotagged asset photos, bank transfer proofs)? |
| **Verification & Inspection** | Who performs desk verification vs. physical field verification, and what triggers a physical visit? |
| **Discrepancy Handling** | How are legitimate plan substitutions, price variances, or unreadable receipts resolved without unfair beneficiary penalties? |
| **Existing Systems** | Are records currently managed in Core Banking Systems (CBS), state portals, spreadsheets, or paper files? |

## 2. Verified System Capabilities vs. Unverified Operational Assumptions
- **Verified in LoanTrack RC1:** End-to-end OCR/table extraction (`PaddleOCR PP-OCRv5 CPU` + `RF Document Router` + `V3 Table Intelligence`), purchase classification, approved-plan matching, duplicate detection, explainable review prioritisation, and human-only final decisions (`34/34` backend tests, `7/7` frontend tests, `1/1` Playwright E2E).
- **Unverified Assumptions (Require Pilot Confirmation):**
  1. Whether beneficiaries have reliable smartphone/PDF access to upload invoices directly versus submitting via field officers/BCs.
  2. How often real-world purchases rely on handwritten/non-GST cash memos where OCR accuracy is currently unvalidated.
  3. Whether institutions can supply machine-readable approved expense lines per loan.
