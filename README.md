# Support Ticket Resolution Agent

An AI-assisted support operations application that takes a customer ticket from
intake to an approved, human-reviewed response: it classifies the ticket,
retrieves relevant knowledge-base (KB) passages with RAG, drafts a reply and
solution with Azure OpenAI, and keeps a human agent in control of editing,
approving, and resolving.

> **Bring your own keys.** This repository contains no API keys or cloud
> endpoints. AI generation works only after you copy `.env.example` to `.env`
> and fill in your own Azure OpenAI resource. Without it, the app still runs
> and AI suggestions fail honestly with status `FAILED` instead of faking a
> response.

## What it does

Support teams spend much of their time re-reading tickets, searching internal
docs, and drafting similar replies. This app shortens that loop:

1. **Intake** — create a ticket in the UI, or ingest one from Zendesk via webhook.
2. **Retrieve** — search the KB (Chroma vector store, Azure embeddings) for
   passages relevant to the conversation.
3. **Draft** — Azure OpenAI returns a structured suggestion: category,
   subcategory, sentiment, priority, language, confidence, a customer reply,
   and an internal solution, with the KB sources it used.
4. **Review** — a human edits the draft (every save is versioned), then
   approves or rejects it. Nothing is sent to the customer automatically.
5. **Resolve** — mark the ticket resolved; every step is written to an audit log.

### Use cases

- Internal IT / product support desks that want AI drafts with human approval.
- Teams with existing help-center or runbook documents they want searchable
  by meaning (RAG) rather than keywords.
- A reference MVP for FastAPI + Next.js + Azure OpenAI + Chroma architecture.

## Features

- **Ticket lifecycle** — create, list, view, message, attach files (with text
  extraction), update status/priority, delete.
- **AI workflow** — generate suggestion, save edited draft (`IN_REVIEW`),
  approve/reject, mark ticket `RESOLVED`; classification is synced back onto
  the ticket so the queue shows category/sentiment/priority.
- **Knowledge base** — upload documents (`.txt`, `.md`, `.csv`, `.json`,
  `.log`, PDF), view/open/edit text documents, reindex on save, delete with
  vector-chunk cleanup, and a retrieval-quality diagnostics endpoint.
- **Zendesk ingestion** — `POST /api/v1/tickets/ingest/zendesk` with optional
  shared-token validation.
- **Audit trail** — ticket, suggestion, KB, and ingestion events are recorded
  and readable via `GET /api/v1/admin/audit`.
- **Runs anywhere** — SQLite + local Chroma fallback for a laptop demo;
  PostgreSQL + Redis + Chroma + worker via Docker Compose.

## Architecture

```mermaid
flowchart LR
    subgraph Client
        UI["Next.js frontend<br/>(App Router, TypeScript)"]
    end
    subgraph Backend["FastAPI backend (/api/v1)"]
        API["Routes: health · tickets · ai · kb · users · admin"]
        ORCH["TicketAIOrchestrator"]
        RAG["RAG service"]
        ING["KB ingestion<br/>(extract → chunk → embed)"]
        API --> ORCH
        ORCH --> RAG
        API --> ING
        ING --> RAG
    end
    DB[("SQLite (local) /<br/>PostgreSQL (Docker)")]
    CHROMA[("Chroma<br/>vector store")]
    AZURE["Azure OpenAI<br/>(chat + embeddings)<br/>your resource"]
    ZD["Zendesk webhook"]
    WORKER["RQ worker (optional)"]
    REDIS[("Redis")]

    UI -->|REST| API
    API --> DB
    RAG --> CHROMA
    RAG -->|embeddings| AZURE
    ORCH -->|classification + draft| AZURE
    ZD -->|POST /tickets/ingest/zendesk| API
    WORKER --> REDIS
    WORKER --> DB
```

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) ·
[docs/SPEC.md](docs/SPEC.md) · [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md)

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14 (App Router), React 18, TypeScript |
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic 2 |
| AI | Azure OpenAI (chat completions + embeddings), bring your own resource |
| Retrieval | Chroma (HTTP service or local persistent fallback) |
| Database | SQLite by default; PostgreSQL 16 in Docker Compose |
| Queue (optional) | Redis 7 + RQ worker |
| Documents | pdfplumber / PyMuPDF text extraction |
| Tooling | pytest, GitHub Actions CI, Docker Compose |

## Repository structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/v1/routes/   # health, tickets, ai, kb, users, admin
│   │   ├── services/        # orchestrator, rag, azure_openai, kb/zendesk ingestion
│   │   ├── core/            # settings, logging, tenant helper
│   │   ├── jobs/            # optional Redis/RQ worker
│   │   ├── main.py          # FastAPI entry point
│   │   ├── models.py        # SQLAlchemy models
│   │   ├── schemas.py       # Pydantic request/response models
│   │   └── crud.py          # database access functions
│   ├── data/kb/             # sample KB documents; uploads land here locally
│   ├── tests/               # pytest suite (no cloud credentials needed)
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── app/                 # Next.js routes: /tickets, /knowledge-base, /admin, /settings
│   └── src/                 # API client, components, shared types
├── docs/                    # architecture, setup, spec, user guide
├── infra/docker/            # backend & frontend Dockerfiles
├── scripts/                 # run helpers (.ps1 for Windows, .sh for macOS/Linux)
├── docker-compose.yml
├── .env.example             # placeholder configuration template (copy to .env)
└── REQUIREMENTS.md          # runtime requirements summary
```

## Prerequisites

- **Python 3.11+** and **Node.js 20+** (npm 10+) for local development, **or**
- **Docker** with Compose v2 for the full-stack container setup.
- An **Azure OpenAI** resource with a chat deployment and an embedding
  deployment, if you want AI generation and semantic KB search. The app runs
  without it; suggestions then return `FAILED` and KB search falls back to
  Chroma's built-in embeddings.

## Setup

Full walkthrough: [docs/SETUP.md](docs/SETUP.md). The short version:

### 1. Configure environment

Copy the template and fill in **your own** values (`.env` is git-ignored and
must never be committed):

```bash
cp .env.example .env          # macOS / Linux
Copy-Item .env.example .env   # Windows PowerShell
```

Placeholder values copied verbatim from the template are treated as unset, so
a fresh checkout starts safely with AI disabled.

### 2. Backend

```bash
# macOS / Linux
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd backend && ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
# Windows PowerShell
py -m venv .venv
.venv\Scripts\pip install -r backend\requirements.txt
cd backend; ..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Or use the helpers: `./scripts/run-backend.sh` / `.\scripts\run-backend.ps1`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Or `./scripts/run-frontend.sh` / `.\scripts\run-frontend.ps1`.
`./scripts/run-all.sh` (or `run-all.ps1`) starts both.

### 4. Open the app

| Surface | URL |
|---|---|
| Web UI | http://127.0.0.1:3000 |
| API docs (OpenAPI) | http://127.0.0.1:8000/docs |
| Health check | http://127.0.0.1:8000/api/v1/health |

## Environment variables

All configuration lives in one root `.env` (see `.env.example`). Every setting
has a safe local default except the Azure values, which only you can supply.

| Variable | Required | Default / placeholder | Purpose |
|---|---|---|---|
| `DATABASE_URL` | No | `sqlite:///./support_agent.db` | SQLAlchemy database URL |
| `REDIS_URL` | No | `redis://localhost:6379/0` | Queue connection for the optional worker |
| `CHROMA_HOST` / `CHROMA_PORT` | No | `localhost` / `8001` | Chroma HTTP service; local persistent fallback if unreachable |
| `KB_STORAGE_PATH` | No | `data/kb` | Where KB uploads and attachments are stored |
| `DEFAULT_ORG_ID` | No | `org_primary` | Tenant id applied to new records |
| `CORS_ORIGINS` | No | `http://localhost:3000,http://127.0.0.1:3000` | Browser origins allowed to call the API |
| `JWT_SECRET` | No | placeholder | Reserved for future auth; set a long random value when deploying |
| `AZURE_OPENAI_API_KEY` | For AI | `your-azure-openai-api-key` | Your Azure OpenAI key |
| `AZURE_OPENAI_ENDPOINT` | For AI | `https://your-resource-name.openai.azure.com/` | Your Azure OpenAI endpoint |
| `AZURE_OPENAI_API_VERSION` | For AI | `2024-10-21` | Azure OpenAI API version |
| `AZURE_OPENAI_CHAT_DEPLOYMENT` | For AI | `your-chat-deployment-name` | Chat model deployment name |
| `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` | For AI/KB search | `your-embedding-deployment-name` | Embedding deployment name |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | No | _(empty)_ | Legacy fallback for the chat deployment |
| `ZENDESK_WEBHOOK_TOKEN` | No | _(empty = check disabled)_ | Shared token required in `X-Zendesk-Token` header |
| `NEXT_PUBLIC_API_BASE_URL` | No | `http://127.0.0.1:8000/api/v1` | Browser-facing API base URL |
| `API_BASE_URL` | No | _(falls back to above)_ | Server-side API URL (Docker Compose sets it) |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | Docker only | placeholder password | Compose PostgreSQL credentials — change the password |

## Docker

```bash
cp .env.example .env   # fill in your Azure values + a real POSTGRES_PASSWORD
docker compose up --build
```

This starts the frontend (3000), backend (8000), RQ worker, PostgreSQL (5432),
Redis (6379), and Chroma (8001). Inside Compose, the backend/worker are
pointed at the internal `postgres`/`redis`/`chroma` services automatically,
and the frontend's server components use `API_BASE_URL=http://backend:8000/api/v1`
while the browser uses `NEXT_PUBLIC_API_BASE_URL`. Stop with
`docker compose down` (add `-v` to also delete data volumes).

## API endpoints

Base path: `/api/v1`. Interactive docs at `/docs` when the backend is running.

| Area | Endpoints |
|---|---|
| Health | `GET /health`, `GET /ready` |
| Tickets | `POST /tickets`, `GET /tickets`, `GET /tickets/{id}`, `PATCH /tickets/{id}`, `DELETE /tickets/{id}`, `POST /tickets/{id}/messages`, `POST /tickets/{id}/attachments`, `GET /tickets/{id}/suggestions`, `POST /tickets/ingest/zendesk` |
| AI | `POST /ai/suggestions`, `GET /ai/suggestions/{id}`, `PATCH /ai/suggestions/{id}/draft`, `POST /ai/suggestions/{id}/approve`, `POST /ai/suggestions/{id}/reject` |
| Knowledge base | `POST /kb/documents`, `GET /kb/documents`, `GET /kb/documents/{id}`, `DELETE /kb/documents/{id}`, `GET /kb/documents/{id}/content`, `PUT /kb/documents/{id}/content`, `GET /kb/documents/{id}/file`, `POST /kb/documents/{id}/reindex`, `GET /kb/quality?q=...` |
| Admin | `GET /admin/audit`, `GET /admin/runtime-config` (non-secret values only), `GET /admin/users` → `501` placeholder |
| Auth/users | `POST /auth/login`, `GET /users/me` → `501` placeholders (no auth provider yet) |

Status model: tickets start `NEW` and become `RESOLVED`; suggestions move
`DRAFT → IN_REVIEW → APPROVED`/`REJECTED` (or `FAILED` on generation error);
KB documents move `PENDING → INDEXING → INDEXED`/`FAILED`.

## Testing

Backend tests need no cloud credentials — they use a throwaway SQLite
database and verify the honest `FAILED` path when Azure is unconfigured:

```bash
.venv/bin/pip install -r backend/requirements.txt -r backend/requirements-dev.txt
cd backend && ../.venv/bin/python -m pytest -q
```

Frontend:

```bash
cd frontend
npm ci
npm run typecheck
npm run build
```

CI (`.github/workflows/ci.yml`) runs backend tests on Python 3.11/3.12,
frontend typecheck + build on Node 20, and a hygiene check that fails if a
real `.env` is ever tracked.

## Troubleshooting

- **Port already in use (8000/3000)** — another backend/frontend is running.
  Check `http://127.0.0.1:8000/api/v1/health`; stop the old process or change
  the port, and update `NEXT_PUBLIC_API_BASE_URL` to match.
- **Frontend cannot reach the backend** — confirm the backend is on
  `127.0.0.1:8000`, `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000/api/v1`,
  then restart `npm run dev` (public env vars are read at startup/build).
- **AI suggestion is `FAILED`** — Azure OpenAI is unconfigured or rejected the
  call. Verify key, endpoint, API version, and deployment names in `.env`;
  placeholder values are treated as unset. Check backend logs for the provider
  error class recorded in the suggestion's safety flags.
- **KB document stuck or `FAILED`** — ingestion is synchronous in the API
  path; check the document's `error_message`, fix the file, and use
  **Reindex**. If Chroma is unreachable, the backend falls back to a local
  persistent store under `KB_STORAGE_PATH/chroma_local`.
- **Category/sentiment show `-` in the queue** — they are populated when a
  suggestion is generated; run **Generate** once for older tickets.
- **Docker frontend loads but data is empty** — the browser must reach the
  backend at `NEXT_PUBLIC_API_BASE_URL`; if you changed ports/hosts, rebuild
  the frontend image so the new value is baked into the client bundle.

## Security notes

- **Users bring their own keys.** No credentials, endpoints, or connection
  strings are committed; `.env.example` contains placeholders only, and
  `.gitignore`/`.dockerignore` exclude real `.env` files from git and images.
- If a real secret was ever committed or shared, treat it as compromised:
  rotate it in Azure/your provider first, then clean history. Removing the
  file in a later commit does not un-expose it.
- Set `ZENDESK_WEBHOOK_TOKEN` before exposing the Zendesk ingest endpoint,
  restrict `CORS_ORIGINS` to your real frontend origin, and change the
  Compose `POSTGRES_PASSWORD` placeholder before any shared deployment.
- There is **no authentication yet** (`/auth/login`, `/users/me`,
  `/admin/users` return `501`). Do not expose this app to untrusted networks
  until auth is implemented. See [SECURITY.md](SECURITY.md).

## Limitations & roadmap

Honest current state — this is an MVP, not a production support platform:

- No auth, user management, or per-user permissions; single default org.
- Tables are created on startup (`create_all`); no Alembic migrations yet.
- AI generation and KB ingestion are synchronous in the request path; the
  Redis/RQ worker exists but is not wired into the API flow.
- Approved replies are stored, not sent — no outbound email/Zendesk reply.
- No analytics dashboard, SLA tracking, or rate limiting.

Planned next steps: real authentication + RBAC, Alembic migrations, queued
generation/ingestion, outbound reply delivery, and an analytics view.

## Documentation

- [User guide](docs/USER_GUIDE.md) — using tickets, AI review, and the KB
- [Setup guide](docs/SETUP.md) — Windows/macOS/Linux and Docker in detail
- [Architecture](docs/ARCHITECTURE.md) — components and request flows
- [Implementation spec](docs/SPEC.md) — routes, services, known gaps
- [Project structure](docs/PROJECT_STRUCTURE.md) — where code lives
- [Requirements](REQUIREMENTS.md) — runtime/dependency summary

## Contributing & license

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under the
[MIT License](LICENSE).
