# Support Ticket Resolution Agent — User Guide

This guide describes exactly how to use the current application.

## Quick Start
Start the app first (see [SETUP.md](SETUP.md)), then:
1. Open UI: http://127.0.0.1:3000
2. Create a ticket in Tickets page
3. Open the ticket
4. Click Generate in AI Suggestion Panel
5. Review/edit reply and solution
6. Click Save Draft
7. Click Approve
8. Click Mark Resolved

## 1) Tickets Page

### New Ticket form
- Subject: short issue title
- Customer Name: optional
- Customer Email: required
- Initial customer message: full issue details
- Create: adds ticket to queue

### Ticket Queue table
- Shows subject, status, priority, category, sentiment, updated time
- Delete button removes unwanted/test tickets

## 2) Ticket Detail Page

### AI Suggestion Panel actions
- Generate: calls AI and creates a new suggestion draft
- Save Draft: saves edited reply/solution and sets status to IN_REVIEW
- Approve: marks suggestion as APPROVED
- Mark Resolved: updates ticket status to RESOLVED (enabled after approval)

### What happens after Approve
- Suggestion status becomes APPROVED
- Approved content remains in app for operational use
- It does not auto-send to customer by default

## 3) Knowledge Base Page

### KB actions
- Upload: add document to KB
- View: load document content metadata/content
- Open: open original file in new tab
- Edit: edit text-based files (.txt, .md, .csv, .json, .log)
- Save Changes: writes file and reindexes
- Delete: removes KB document and file

### Storage
- Files are stored under backend/data/kb (default local path)

### Ingestion behavior
- KB ingestion runs synchronously in API flow
- Redis/worker is not required for current local KB upload/indexing

## 4) How Category/Sentiment appear in queue
- When Generate succeeds, AI classification is now written back to the ticket.
- Queue columns Category/Sentiment/Priority update from that data.
- For older tickets with '-', run Generate once to populate.

## 5) Zendesk ingest
- Endpoint: POST /api/v1/tickets/ingest/zendesk
- With public backend URL + webhook setup, incoming Zendesk payloads create tickets in this app.
- Optional token validation via header X-Zendesk-Token and env ZENDESK_WEBHOOK_TOKEN.

## 6) API reference (used in UI)

### Tickets
- POST /api/v1/tickets
- GET /api/v1/tickets
- GET /api/v1/tickets/{ticket_id}
- PATCH /api/v1/tickets/{ticket_id}
- DELETE /api/v1/tickets/{ticket_id}
- POST /api/v1/tickets/{ticket_id}/messages
- POST /api/v1/tickets/{ticket_id}/attachments
- GET /api/v1/tickets/{ticket_id}/suggestions

### AI
- POST /api/v1/ai/suggestions
- GET /api/v1/ai/suggestions/{suggestion_id}
- PATCH /api/v1/ai/suggestions/{suggestion_id}/draft
- POST /api/v1/ai/suggestions/{suggestion_id}/approve
- POST /api/v1/ai/suggestions/{suggestion_id}/reject

### Knowledge Base
- POST /api/v1/kb/documents
- GET /api/v1/kb/documents
- GET /api/v1/kb/documents/{doc_id}
- GET /api/v1/kb/documents/{doc_id}/content
- PUT /api/v1/kb/documents/{doc_id}/content
- GET /api/v1/kb/documents/{doc_id}/file
- POST /api/v1/kb/documents/{doc_id}/reindex
- DELETE /api/v1/kb/documents/{doc_id}
- GET /api/v1/kb/quality

## 7) Admin and Settings pages
- **Settings** shows non-secret runtime configuration loaded from the backend
  (deployment names, Chroma host/port, KB path). Secrets are never displayed.
- **Admin** shows the same runtime config plus recent audit events. User
  management is not implemented yet and reports a 501 placeholder.

## 8) Common issues

### Suggestion FAILED
Azure OpenAI is not configured or rejected the call. Check the key, endpoint,
API version, and deployment names in the root `.env` (placeholder values from
`.env.example` count as unset). The rest of the app works without Azure; only
AI generation and semantic KB search need it.

### Category/Sentiment still '-'
Generate suggestion for that ticket once; then refresh queue.

### Port conflicts on 3000/8000
Stop the process using the port, then restart frontend/backend.
