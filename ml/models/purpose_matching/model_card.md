# Model Card — LoanTrack Loan-Purpose Matcher (`HybridMatcher`)

- **Architecture:** Hybrid deterministic + semantic matcher combining Phase 4 expense category & confidence, `all-MiniLM-L6-v2` cosine similarity, synonym/fuzzy matching, explicit plan restriction checks, and deterministic `budget_validator.py`.
- **Outputs:** `ALIGNED`, `POSSIBLY_ALIGNED`, `NOT_MATCHED_TO_PROVIDED_PLAN`, `INSUFFICIENT_INFORMATION` (separate from budget validation; never outputs `FRAUD`).
- **Held-Out Test Metrics (`n=12`):** Macro F1 = `0.8106`, `ALIGNED` Precision = `1.0000`, False-Alignment Rate = `0.0000`.
- **Limitations:** Evaluated on `72` synthetic scenarios (`SYNTHETIC_LABEL`). Must be validated on human-reviewed government-loan utilisation records before autonomous use.
