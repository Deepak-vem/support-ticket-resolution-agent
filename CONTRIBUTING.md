# Contributing

Thanks for helping improve the Support Ticket Resolution Agent.

## Getting set up

Follow [docs/SETUP.md](docs/SETUP.md). In short: copy `.env.example` to
`.env` (your own Azure values, or leave placeholders — the app and tests run
without them), install backend and frontend dependencies, and start both
servers with the `scripts/` helpers for your OS.

## Before you open a pull request

Run the same checks as CI:

```bash
# Backend
.venv/bin/pip install -r backend/requirements.txt -r backend/requirements-dev.txt
cd backend && ../.venv/bin/python -m pytest -q

# Frontend
cd frontend && npm ci && npm run typecheck && npm run build
```

- Add or update tests for behavior changes (`backend/tests/`).
- Keep `backend/app/schemas.py` and `frontend/src/types.ts` in sync.
- Keep route handlers thin; put logic in `backend/app/services/` or `crud.py`.
- Update the README/docs when you change setup, endpoints, or env vars.

## Secrets — hard rules

- Never commit a real `.env`, API key, endpoint, token, password, or
  connection string. `.env.example` must contain placeholders only.
- Use `customer@example.com`-style fake data in tests and docs.
- If you think a secret was exposed, say so in the PR immediately so it can
  be rotated; do not paste the secret itself anywhere.

## Pull requests

- One logical change per PR, with a clear title and a short description of
  what changed and how it was tested.
- Note any new environment variables and add them to `.env.example` and the
  README table in the same PR.
- Call out breaking API changes explicitly.
