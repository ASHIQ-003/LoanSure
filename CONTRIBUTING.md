# Contributing to LoanTrack

Thank you for contributing to LoanTrack!

## Branching & Pull Request Workflow
1. Branch from `main` using a descriptive prefix (`feat/...`, `fix/...`, `docs/...`, `chore/...`).
2. Do **not** commit directly to `main`.
3. Keep pull requests focused and follow [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md).

## Before Opening a PR
- Run backend tests: `pytest ml/tests/ -v`
- Run frontend tests & build: `cd web && npm test && npm run build`
- Never commit `.env.local`, API keys, service-account keys, databases (`*.db`), raw datasets, or real beneficiary documents.
- Preserve existing frozen V1/V2 model artefacts and human-in-the-loop guardrails (`allow_auto_verify=false`, `allow_auto_reject=false`, `allow_auto_fraud_label=false`).
