# Support Ticket Resolution Agent - Implementation Spec

This repository is an executable MVP with backend API, frontend dashboard, Azure-powered AI generation, and RAG-backed knowledge retrieval.

## Architecture Snapshot
- Backend API: FastAPI under /api/v1
- Data: SQLAlchemy models with startup table creation
- AI generation: Azure OpenAI chat completion
- Retrieval: Chroma collection with Azure embeddings
- KB ingestion: synchronous processing in API request path
- Frontend: Next.js App Router with ticket and KB workflows

## Implemented Backend Route Groups
- health
	- GET /health
	- GET /ready
- tickets
	- POST /tickets
	- GET /tickets
	- GET /tickets/{ticket_id}
	- DELETE /tickets/{ticket_id}
	- PATCH /tickets/{ticket_id}
	- POST /tickets/{ticket_id}/messages
	- POST /tickets/{ticket_id}/attachments
	- GET /tickets/{ticket_id}/suggestions
	- POST /tickets/ingest/zendesk
- ai
	- POST /ai/suggestions
	- GET /ai/suggestions/{suggestion_id}
	- PATCH /ai/suggestions/{suggestion_id}/draft
	- POST /ai/suggestions/{suggestion_id}/approve
	- POST /ai/suggestions/{suggestion_id}/reject
- kb
	- POST /kb/documents
	- GET /kb/documents
	- GET /kb/documents/{doc_id}
	- DELETE /kb/documents/{doc_id}
	- GET /kb/documents/{doc_id}/content
	- GET /kb/documents/{doc_id}/file
	- PUT /kb/documents/{doc_id}/content
	- POST /kb/documents/{doc_id}/reindex
	- GET /kb/quality
- users
	- POST /auth/login returns 501 (provider not configured)
	- GET /users/me returns 501 (provider not configured)
- admin
	- GET /admin/users returns 501 (provider not configured)
	- GET /admin/audit returns recorded audit events (limit/offset/action/entity_type filters)
	- GET /admin/runtime-config returns selected non-secret runtime values (deployments, API version, Chroma host/port, KB path)

## Implemented Services
- azure_openai
	- Raises explicit runtime errors when not configured or Azure calls fail
	- No synthetic fallback content
- rag
	- Retrieves by org_id with top_k
	- Provides diagnostics endpoint payload
	- Uses HTTP client first, local persistent client fallback, then no-op collection fallback
	- Supports chunk deletion for KB document remove flow
- orchestrator
	- Builds conversation context from ticket messages
	- Optionally includes KB sources
	- Creates DRAFT suggestion on success
	- Creates FAILED suggestion with safety flag on errors
	- Syncs generated category/sentiment/priority to ticket list fields
- kb_ingestion
	- Supports PDF text extraction (pdfplumber with PyMuPDF fallback)
	- Reads text files via utf-8/ignore
	- Chunks and indexes with embeddings
- zendesk_ingestion
	- Maps webhook payload fields to internal ticket create schema

## Frontend Surface
- / redirects to /tickets
- /tickets
	- New ticket form
	- Ticket queue table
	- Ticket delete action
- /tickets/[ticketId]
	- Message thread
	- Attachment upload
	- AI suggestion panel (Generate, Save Draft, Approve, Mark Resolved)
- /knowledge-base
	- KB document upload
	- Document list with View/Open/Edit/Delete actions
	- Reindex and status visibility
- /admin
	- MVP placeholder page
- /settings
	- Reads runtime config via backend

## Data and Runtime Behavior
- Configuration comes from environment variables, then the repo-root .env (see .env.example); placeholder values are treated as unset
- Local backend defaults to SQLite with no .env required
- Docker stack uses the PostgreSQL/Redis/Chroma services from docker-compose.yml
- KB indexing is synchronous in current local/API flow (worker not required)
- Suggestion generation is synchronous in AI route (not queued)

## Constraints and Known Gaps
- Auth/user/admin providers are intentionally not integrated (501 placeholders); do not expose to untrusted networks
- No Alembic migrations yet (tables are created on startup)
- AI generation and KB ingestion are synchronous; the Redis/RQ worker is not wired into the API flow
- Approved replies are stored, not sent to customers
- No advanced analytics dashboard, SLA tracking, or rate limiting yet

See ARCHITECTURE.md for component flows and SETUP.md for running the app.
