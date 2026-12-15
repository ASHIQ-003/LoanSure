# LoanSure Controlled Pilot Scope

LoanSure operates strictly in **decision-support mode** (`ml/configs/pilot_config.yaml`):
- No automated loan rejection, fraud accusation, or financial enforcement.
- Human officials retain authority for all final verification decisions.
- Pilot data (`ml/data/LoanSure_pilot.db`) is isolated from synthetic demo data (`ml/data/LoanSure.db`), requires formal institutional permission (`permission_ref`) and PII redaction, and is tracked in `reports/phase16/`.
