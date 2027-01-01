# Architecture

## Overview

The Support Ticket Resolution Agent is a two-tier web app with an AI
orchestration layer:

- **Frontend** — Next.js 14 App Router (React + TypeScript). Server components
  fetch initial data from the API; client components handle ticket creation,
  the AI review panel, and KB management.
- **Backend** — FastAPI under `/api/v1`, SQLAlchemy models, Pydantic schemas.
  Route handlers stay thin; business logic lives in `backend/app/services/`
  and `backend/app/crud.py`.
- **AI** — Azure OpenAI (user-supplied resource) for chat classification /
  drafting and for embeddings.
- **Retrieval** — Chroma vector store. The backend tries the Chroma HTTP
  service first, then a local persistent client under
  `KB_STORAGE_PATH/chroma_local`, then a no-op fallback so the API still
  starts when neither is available.
- **Storage** — SQLite by default (zero-setup local runs); PostgreSQL in
  Docker Compose. KB files and ticket attachments live on disk under
  `KB_STORAGE_PATH`.

```mermaid
flowchart TB
    UI["Next.js UI<br/>/tickets · /tickets/[id] · /knowledge-base · /admin · /settings"]
    subgraph API["FastAPI /api/v1"]
        T["tickets routes"]
        AI["ai routes"]
        KB["kb routes"]
        ADM["admin routes"]
        ORCH["TicketAIOrchestrator"]
        RAG["RAGService"]
        ING["KBIngestionService"]
        AOAI["AzureOpenAIService"]
        AI --> ORCH
        ORCH --> RAG
        ORCH --> AOAI
        RAG --> AOAI
        KB --> ING
        ING --> RAG
    end
    DB[("SQLite / PostgreSQL")]
    CH[("Chroma")]
    AZ["Azure OpenAI<br/>(your resource)"]
    UI --> API
    T --> DB
    AI --> DB
    KB --> DB
    ADM --> DB
    RAG --> CH
    AOAI --> AZ
```

## Request flows

### Ticket + AI suggestion

1. `POST /tickets` creates the ticket and its first customer message, plus an
   audit event.
2. `POST /ai/suggestions` loads the ticket, builds conversation context from
   its messages, optionally retrieves the top KB chunks for the ticket's org,
   and asks Azure OpenAI for strict-JSON classification + reply + solution.
3. On success the suggestion is stored as `DRAFT` (with sources and an initial
   version row) and category/sentiment/priority are synced onto the ticket.
   On any provider/config error it is stored as `FAILED` with a
   `generation_error:<ExceptionClass>` safety flag — the API never fabricates
   a draft.
4. `PATCH /ai/suggestions/{id}/draft` stores a new version and moves the
   suggestion to `IN_REVIEW`; `approve`/`reject` finalize it. Resolving is a
   separate ticket update (`PATCH /tickets/{id}` with `status=RESOLVED`), and
   approved text is **not** sent to the customer automatically.

### Knowledge base

1. `POST /kb/documents` saves the upload under `KB_STORAGE_PATH`, creates the
   document row, then synchronously extracts text (PDF via pdfplumber with a
   PyMuPDF fallback; plain text otherwise), chunks it (1200 chars, 200
   overlap), embeds chunks (Azure embeddings, falling back to Chroma's
   default embedding function), and indexes them with org/doc metadata.
2. Editing a text document (`PUT .../content`) or calling `reindex` repeats
   ingestion. Deleting removes the file, its vector chunks, and the row.
3. `GET /kb/quality?q=...` returns retrieval diagnostics (scores, whether the
   text-query fallback was used, LLM configuration status without secrets).

### Zendesk ingestion

`POST /tickets/ingest/zendesk` maps a webhook payload (subject,
description/comment body, requester, tags, priority) to a ticket. If
`ZENDESK_WEBHOOK_TOKEN` is set, the `X-Zendesk-Token` header must match.

## Data model

| Table | Purpose |
|---|---|
| `tickets` | Subject, status, priority, category, sentiment, tags, customer metadata, org |
| `ticket_messages` | Conversation thread (customer/agent/system) |
| `ticket_attachments` | Uploaded files + extracted text |
| `ai_suggestions` | Classification, reply/solution, sources, safety flags, status |
| `ai_suggestion_versions` | Every draft edit, in order |
| `kb_documents` | KB file metadata + ingestion status/error |
| `audit_events` | Append-only operational events |

All tenant-owned rows carry `org_id`; queries are scoped by it
(`DEFAULT_ORG_ID` unless a caller passes one explicitly). There is no user
auth yet, so this is data partitioning, not a security boundary.

## Configuration & secrets

Settings load from environment variables, then the repo-root `.env`
(`backend/app/core/config.py`). Local-safe defaults let the API and tests run
with no secrets; placeholder values from `.env.example` are treated as unset.
The frontend reads `NEXT_PUBLIC_API_BASE_URL` in the browser and may use
`API_BASE_URL` for server-side fetches (Docker Compose uses this split).

## Optional worker

`backend/app/jobs/` contains Redis/RQ task definitions and a worker entry
point (`python -m app.jobs.worker`, started by Compose). The current API flow
does generation and ingestion synchronously and does not enqueue jobs; the
worker is scaffolding for moving that work off the request path.

## Known limitations

See the README's *Limitations & roadmap* and [SPEC.md](SPEC.md): no auth,
no migrations, synchronous AI/KB work, no outbound reply delivery.
