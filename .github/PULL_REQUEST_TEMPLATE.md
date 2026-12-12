## Summary
Describe what changed and why.

## Area Affected
- [ ] ML pipeline (`ml/src/`)
- [ ] FastAPI backend / DB (`ml/src/api/`)
- [ ] Frontend (`web/`)
- [ ] GCP deployment (`deploy/gcp/`)
- [ ] Documentation / reports (`docs/`, `reports/`, `README.md`)

## Verification Checklist
- [ ] Backend tests pass (`pytest ml/tests/ -v`)
- [ ] Frontend tests & build pass (`cd web && npm test && npm run build`)
- [ ] No secrets, `.env.local`, `*.db`, raw datasets, or real beneficiary PII included
- [ ] Human-in-the-loop guardrails preserved (`allow_auto_verify=false`, `allow_auto_reject=false`)
