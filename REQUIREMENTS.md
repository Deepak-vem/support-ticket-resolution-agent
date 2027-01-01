# Requirements and Environment Setup

Full instructions: [docs/SETUP.md](docs/SETUP.md). This file is the summary.

## Runtime requirements
- Python 3.11+ (backend)
- Node.js 20+ and npm 10+ (frontend)
- Docker with Compose v2 (optional alternative: full stack in containers)
- Azure OpenAI resource with chat + embedding deployments (optional to start;
  required for AI generation and semantic KB search — bring your own keys)
- Redis 7 / PostgreSQL 16 / Chroma are provided by Docker Compose; basic
  local runs need none of them (SQLite + local Chroma fallback)

## Dependencies
- Backend: `backend/requirements.txt` (runtime), `backend/requirements-dev.txt`
  (pytest/httpx for tests); metadata in `backend/pyproject.toml`
- Frontend: `frontend/package.json` / `package-lock.json` (`npm ci`)

## Environment
- Copy `.env.example` to `.env` in the repository root and fill in your own
  values. `.env` is git-ignored and must never be committed; the example file
  contains placeholders only, and placeholder values are treated as unset.
- Minimum for AI: `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`,
  `AZURE_OPENAI_CHAT_DEPLOYMENT`, `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`
  (plus `AZURE_OPENAI_API_VERSION`).
- Recommended: a long random `JWT_SECRET`, `ZENDESK_WEBHOOK_TOKEN` when the
  Zendesk ingest endpoint is reachable, and a real `POSTGRES_PASSWORD` for
  Docker Compose. See the README environment table for every variable.

## Run
- macOS/Linux: `./scripts/run-all.sh` (or `run-backend.sh` / `run-frontend.sh`)
- Windows: `.\scripts\run-all.ps1` (or the individual `.ps1` helpers)
- Docker: `docker compose up --build`
- UI http://127.0.0.1:3000 · API docs http://127.0.0.1:8000/docs

KB ingestion and AI generation run synchronously in the API path; the
Redis/RQ worker (`python -m app.jobs.worker`) is optional scaffolding.
