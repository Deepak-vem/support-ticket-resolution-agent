# Project Structure

## Top-level
- `backend/` — FastAPI API, database models, business logic, integrations, tests.
- `frontend/` — Next.js UI and API client wrappers.
- `docs/` — Architecture, setup, spec, and user-facing documentation.
- `infra/docker/` — Backend and frontend Dockerfiles.
- `scripts/` — Local run helpers (`.ps1` for Windows, `.sh` for macOS/Linux).
- `.env.example` — Placeholder configuration template; copy to `.env` (git-ignored, never commit real values).
- `docker-compose.yml` — Full-stack local deployment (frontend, backend, worker, PostgreSQL, Redis, Chroma).
- `.github/workflows/ci.yml` — Backend tests, frontend typecheck/build, `.env` hygiene check.

## Backend (`backend/`)
- `app/main.py` — FastAPI entry point, CORS, router registration, startup table creation.
- `app/api/v1/routes/` — HTTP route handlers by domain (`health`, `tickets`, `ai`, `kb`, `users`, `admin`).
- `app/services/` — Orchestration and integrations (`orchestrator`, `rag`, `azure_openai`, `kb_ingestion`, `zendesk_ingestion`).
- `app/core/` — Settings (`config.py`), logging, tenant helper.
- `app/jobs/` — Optional Redis/RQ worker and task definitions.
- `app/models.py` — SQLAlchemy models. `app/schemas.py` — Pydantic contracts. `app/crud.py` — DB access.
- `data/kb/` — Sample KB documents; local uploads/attachments also land here (runtime files are git-ignored).
- `tests/` — pytest suite; runs against a throwaway SQLite DB with credentials cleared.

## Frontend (`frontend/`)
- `app/` — Next.js App Router pages (`/tickets`, `/tickets/[ticketId]`, `/knowledge-base`, `/admin`, `/settings`).
- `src/components/` — Ticket queue and ticket-detail/AI-review client components.
- `src/api/client.ts` — Backend API request helpers (browser vs server base URL).
- `src/types.ts` — Shared frontend types; keep aligned with `backend/app/schemas.py`.

## Scripts (`scripts/`)
- `run-backend.ps1` / `run-backend.sh` — Start the backend on 127.0.0.1:8000.
- `run-frontend.ps1` / `run-frontend.sh` — Start the frontend dev server on port 3000.
- `run-all.ps1` / `run-all.sh` — Start both.

## Operating rules
- Keep route handlers thin; put logic in `backend/app/services/` or `backend/app/crud.py`.
- Keep API contracts in `backend/app/schemas.py` and `frontend/src/types.ts` aligned.
- Never commit real secrets: `.env` stays local, `.env.example` stays placeholders only.
- Add new docs under `docs/` and link them from the README.
