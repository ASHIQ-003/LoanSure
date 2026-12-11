# LoanTrack Phase 16 — Authorised Pilot Data Collection Protocol

**Date:** 2026-12-11  
**Templates:** `reports/phase16/templates/pilot_loan_record_template.csv`

## 1. Scope & Target Sample
- **Target Pilot Sample:** `100–200` distinct authorised, anonymised invoice/receipt documents (`>= 500` line items) across multiple real MSME/livelihood activities (e.g., tailoring, retail, dairy, repair, food).
- **Mandatory Separation:** Generic public invoice OCR datasets validate text/table extraction only; they do **not** prove loan-purpose utilisation. Every pilot record must pair the submitted invoice with the loan's **actual approved project plan**.

## 2. Collection & Ingestion Rules
1. **Formal Institutional Permission:** Written authorisation (MoU / data-sharing approval with `permission_ref`) is required before collecting any non-public record.
2. **Data Minimisation & Redaction:** Remove Aadhaar numbers, PANs, bank account numbers, phone numbers, and personal addresses prior to ML ingestion. Use pseudonymous `loan_id_pseudo` and `beneficiary_ref_pseudo`.
3. **Provenance & Versioning:** Record `institution_code`, `scheme_name`, `document_type`, `redaction_verified=TRUE`, and `is_synthetic_demo=FALSE` in the pilot registry.
4. **Separate Pilot DB:** Store pilot records strictly in `ml/data/loantrack_pilot.db`, never mixed with `DEMO-%` records.
