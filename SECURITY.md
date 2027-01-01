# Security Policy

## Reporting a vulnerability

Please report security issues privately to the repository owner (for example
via a private GitHub security advisory, if enabled) rather than opening a
public issue. Include steps to reproduce and the affected version/commit.
Do not include real secrets or customer data in the report.

## Secrets handling

- This project is **bring-your-own-keys**: no API keys, cloud endpoints,
  tokens, passwords, or connection strings are committed. Configuration lives
  in a local, git-ignored `.env` copied from `.env.example` (placeholders
  only). `.dockerignore` also keeps `.env` out of container images.
- If a real secret is ever committed or shared, treat it as compromised:
  **rotate it first** (Azure portal / provider), then clean git history.
  Deleting the file in a later commit does not un-expose it.
- Before any shared deployment: set a long random `JWT_SECRET`, change the
  Docker Compose `POSTGRES_PASSWORD` placeholder, restrict `CORS_ORIGINS` to
  your frontend origin, and set `ZENDESK_WEBHOOK_TOKEN` if the Zendesk ingest
  endpoint is reachable.

## Known security limitations (MVP)

- **No authentication or authorization yet.** `/api/v1/auth/login`,
  `/api/v1/users/me`, and `/api/v1/admin/users` return `501`. Anyone who can
  reach the API can read and modify tickets and KB documents. Run it only on
  trusted networks until auth is implemented.
- `org_id` scoping partitions data but is not a security boundary without auth.
- Uploaded files are stored on local disk; there is no malware scanning or
  content-type allowlist beyond text-extraction handling.
- AI output is always human-reviewed in the UI flow, but the API itself does
  not enforce review before a ticket is marked resolved.

## Supported versions

This is an MVP under active development; only the latest `main` is supported.
