# JobPilot AI

Local-first, AI-powered job discovery and application management platform for personal use.

## Phase 0: Foundation & Architecture

This repository currently contains the Phase 0 foundation:
- Modular FastAPI backend with PostgreSQL + SQLAlchemy + Alembic configuration
- Initial `CandidateProfile` model, schema, repository, service, and API routes
- Extensible job-source adapter interface (`app/integrations/base.py` & `registry.py`)
- React (JSX) + Vite + Tailwind CSS + React Router frontend application shell
- Local-first storage layout (`storage/`) excluded from Git

## Tech Stack

- **Frontend:** React (JSX), Vite, Tailwind CSS, React Router, Lucide React, Recharts
- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic, Alembic
- **Database:** PostgreSQL
- **AI (Planned / Configured):** Ollama (local), Sentence Transformers, Scikit-learn
- **Automation & Parsing (Planned):** Playwright, APScheduler, PyMuPDF, python-docx

## Project Structure

```text
JobPilot-AI/
  backend/
    app/
      api/routes/       # FastAPI route handlers
      core/             # Database, exceptions, logging
      models/           # SQLAlchemy ORM models
      schemas/          # Pydantic request/response schemas
      repositories/     # Data access layer
      services/         # Business logic
      integrations/     # Extensible job-source adapters
      automation/       # Future Playwright/APScheduler tasks
      utils/            # Shared helpers
    alembic/            # Database migrations
    requirements.txt
  frontend/
    src/
      components/       # Reusable UI components
      layouts/          # AppShell, Sidebar, Header
      pages/            # Route pages
      services/         # API client
      utils/            # Formatting & helpers
  storage/              # Local-only resumes, docs, proofs, logs
  docs/                 # Architecture & design docs
```

See [docs/architecture.md](docs/architecture.md) for the database architecture and design decisions.
