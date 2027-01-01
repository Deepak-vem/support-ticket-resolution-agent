# Setup Guide

## Prerequisites

| Tool | Version | Needed for |
|---|---|---|
| Python | 3.11+ | Backend (local) |
| Node.js / npm | 20+ / 10+ | Frontend (local) |
| Docker + Compose v2 | recent | Full-stack containers (alternative to local) |
| Azure OpenAI resource | chat + embedding deployments | AI generation & semantic KB search (optional to start) |
| Redis / Chroma / PostgreSQL | — | Only via Docker, or your own services; not needed for basic local use |

## 1. Configure environment (all platforms)

Copy the placeholder template to `.env` in the repository root and fill in
**your own** Azure OpenAI values:

```bash
cp .env.example .env          # macOS / Linux
```

```powershell
Copy-Item .env.example .env   # Windows PowerShell
```

Notes:

- `.env` is git-ignored. Never commit it or paste real keys into docs/issues.
- Leaving the Azure placeholders untouched is fine for a first run: they are
  treated as unset, the app starts, and AI suggestions return `FAILED` until
  real values are supplied.
- Local defaults use SQLite and a local Chroma fallback, so no database or
  vector service needs installing for a demo.

## 2. Run locally — macOS / Linux

```bash
# Backend (terminal 1)
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
./scripts/run-backend.sh

# Frontend (terminal 2)
./scripts/run-frontend.sh
```

Or start both together with `./scripts/run-all.sh` (Ctrl+C stops both).
Manual equivalents:

```bash
cd backend && ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
cd frontend && npm install && npm run dev
```

## 3. Run locally — Windows (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\pip install -r backend\requirements.txt
.\scripts\run-all.ps1        # or run-backend.ps1 / run-frontend.ps1 separately
```

Manual equivalents:

```powershell
cd backend; ..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
cd frontend; npm install; npm run dev
```

If PowerShell blocks the scripts, run them for this session only with
`Set-ExecutionPolicy -Scope Process Bypass`.

## 4. Verify

- UI: http://127.0.0.1:3000 (redirects to `/tickets`)
- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/api/v1/health → `{"status":"ok"}`

Smoke test: create a ticket → open it → **Generate** (needs Azure configured)
→ edit → **Save Draft** → **Approve** → **Mark Resolved**. Upload a KB file
under **Knowledge Base** and confirm it reaches `INDEXED`.

## 5. Run with Docker Compose

```bash
cp .env.example .env   # set your Azure values and a real POSTGRES_PASSWORD
docker compose up --build
```

Services: frontend `3000`, backend `8000`, worker, PostgreSQL `5432`,
Redis `6379`, Chroma `8001`. Compose overrides the backend/worker database,
Redis, and Chroma addresses to the internal service names, and gives the
frontend `API_BASE_URL=http://backend:8000/api/v1` for server-side fetches
while the browser uses `NEXT_PUBLIC_API_BASE_URL`. Rebuild the frontend image
after changing `NEXT_PUBLIC_API_BASE_URL` (it is baked in at build time).

Stop with `docker compose down`; add `-v` to delete the data volumes too.

## 6. Tests

```bash
.venv/bin/pip install -r backend/requirements.txt -r backend/requirements-dev.txt
cd backend && ../.venv/bin/python -m pytest -q

cd frontend && npm ci && npm run typecheck && npm run build
```

Backend tests use a throwaway SQLite database and cleared credentials, so
they never touch your `.env` data or call Azure.

## Troubleshooting

See the README's *Troubleshooting* section. The most common issues are a
port already in use, `NEXT_PUBLIC_API_BASE_URL` pointing at the wrong host,
and placeholder Azure values (suggestions `FAILED`) — all covered there.
