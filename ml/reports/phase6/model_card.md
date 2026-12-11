# Model Card — LoanTrack Duplicate Evidence Detector (`Hybrid Detector`)

- **Components:** `SHA-256` exact checksum + `pHash/dHash/aHash` perceptual hashing + normalized OCR text similarity (`RapidFuzz` + Jaccard) + structured invoice fingerprint (`GSTIN`, `invoice_number`, `vendor`, `date`, `total`, `line_items`).
- **Outputs:** `EXACT_DUPLICATE`, `VISUAL_NEAR_DUPLICATE`, `CONTENT_NEAR_DUPLICATE`, `POSSIBLE_DUPLICATE`, `NO_MATCH_FOUND`, `INSUFFICIENT_INFORMATION`.
- **Guardrails:** Distinct invoice numbers (`invoice_number_conflict`) prevent flagging legitimate separate purchases from the same vendor/template. Never auto-deletes or auto-rejects submissions; preserves immutable IDs and audit trail.
- **Hardware:** CPU-only (`0.42 ms/pair`, `0 MB` VRAM).
