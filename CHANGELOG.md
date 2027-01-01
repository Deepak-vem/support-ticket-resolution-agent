# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Backend pytest suite (API + unit tests) that runs with no cloud credentials.
- GitHub Actions CI: backend tests on Python 3.11/3.12, frontend typecheck
  and build, and a check that no real `.env` is tracked.
- `docs/ARCHITECTURE.md` and `docs/SETUP.md`; rewritten README with
  architecture diagram, environment table, API reference, and troubleshooting.
- macOS/Linux run scripts (`scripts/*.sh`) alongside the PowerShell helpers.
- `LICENSE` (MIT), `CONTRIBUTING.md`, `SECURITY.md`, `.editorconfig`,
  `.dockerignore`.
- `CORS_ORIGINS` and `API_BASE_URL` configuration; frontend `typecheck` script.

### Changed
- Settings now have safe local defaults and treat `.env.example` placeholder
  values as unset, so a fresh checkout starts with AI honestly disabled.
- Frontend pages that fetch API data render dynamically, so `next build`
  succeeds without a running backend.
- Docker images: cached dependency layers, non-root users, production
  frontend build; Compose healthchecks and internal service addressing.
- FastAPI lifespan startup (replacing deprecated `on_event`), Pydantic v2
  `model_config`, timezone-aware UTC timestamps, lazy heavy imports
  (Azure SDK, PDF libraries) so the API imports without them.

### Removed
- Committed `.env` file. **Any secret that was in it must be rotated** —
  removal does not un-expose history. `.gitignore` now covers `.env*`
  (except `.env.example`).

### Fixed
- Upload filename sanitization (path traversal via crafted filenames).
- KB chunking progress guarantee when overlap ≥ chunk size.
- Package discovery in `backend/pyproject.toml` (subpackages were missing).
- Stale documentation (admin audit behavior, KB content endpoint, env paths).

## [0.1.0]

### Added
- Initial MVP: ticket lifecycle, Azure OpenAI suggestion generation with
  human review/approval, Chroma-backed knowledge base with RAG retrieval,
  Zendesk webhook ingestion, audit log, Next.js UI, Docker Compose stack.
