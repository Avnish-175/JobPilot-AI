# JobPilot AI

Local-first, AI-powered job discovery and application management platform for personal use.

## Implemented: Phases 0–8

The repository currently includes:
- Modular FastAPI backend with PostgreSQL, SQLAlchemy, and a linked Alembic migration history
- Candidate profile and job-search preference APIs
- Resume upload, private local storage, PDF/DOCX text extraction, and structured parsing
- Candidate education, skills, projects, experience, and certification management
- Resume review and candidate-confirmed profile import
- Multi-source job discovery from configured Greenhouse, Lever, Ashby, and SmartRecruiters public boards
- Explainable AI job matching and separate eligibility evaluation with persisted results
- Job-specific resume tailoring and editable cover letters generated from candidate profile facts
- Private ATS-friendly PDF/DOCX export for tailored resumes and cover letters
- Referral contact management from user-provided public company pages, verification states, and editable outreach tracking
- Application lifecycle tracking with validated status transitions, activity events, notes, follow-ups, private evidence upload/download, and tracker statistics
- Playwright-based public application form inspection, controlled filling of mapped candidate fields in a visible browser, attachment of selected private generated resume/cover-letter files, candidate review/correction in the live page, saving reviewed form values back to the application, and explicit browser-session closure; automation never clicks the final submit button
- Deduplicated local notifications for high-match jobs, application status events, follow-ups, and interviews
- Per-candidate notification preferences and unread/read management
- APScheduler-based in-process notification checks, started and stopped with the FastAPI lifecycle (single-worker local deployment)
- SQL-aggregated analytics for jobs, match scores, eligibility, application statuses, and follow-ups
- Job search, filtering, pagination, bookmarking, source-status reporting, and discovery refresh APIs
- Honest manual-link/limited status for sources without permitted automated adapters
- React (JSX) + Vite + Tailwind CSS frontend with dashboard, resume management, notifications, analytics, and profile settings
- Local-first storage layout (`storage/`) excluded from Git

## Tech Stack

- **Frontend:** React (JSX), Vite, Tailwind CSS, React Router, Lucide React, Recharts
- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic, Alembic
- **Database:** PostgreSQL
- **AI (Planned / Configured):** Ollama (local), Sentence Transformers, Scikit-learn
- **Automation & Scheduling:** Playwright, APScheduler, PyMuPDF, python-docx

## Local Setup (Windows PowerShell)

JobPilot uses the currently selected Python installation directly. **Do not create or activate a virtual environment.**

### 1. Configure the environment

Copy `.env.example` to `.env` in the repository root. Update `DATABASE_URL` with your local PostgreSQL username and password, and create the `jobpilot_ai` database if it does not already exist.

### 2. Install backend dependencies

From the repository root:

```powershell
cd backend
python -m pip install -r requirements.txt
```

This installs dependencies into the active Python installation; no virtual environment is created.

### 3. Initialize the database

From the `backend` directory, apply the committed migrations:

```powershell
alembic upgrade head
```

### 4. Start the backend

From the `backend` directory:

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

API documentation: `http://127.0.0.1:8000/docs`

### 5. Start the frontend

Open a second PowerShell terminal. From the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173` in your browser.

## Project Structure

```text
JobPilot-AI/
  backend/
    app/
      api/routes/       # FastAPI route handlers
      core/             # Database, exceptions, logging
      models/           # SQLAlchemy ORM models
      schemas/          # Pydantic request/response models
      repositories/     # Data access layer
      services/         # Business logic
      integrations/     # Extensible job-source adapters
      automation/       # Playwright and APScheduler
      utils/             # Shared helpers
    alembic/             # Database migrations
    requirements.txt
  frontend/
    src/
      components/        # Reusable UI components
      layouts/           # App shell and navigation
      pages/             # Route pages
      services/          # API client
      utils/             # Formatting and helpers
  storage/               # Local-only resumes, docs, proofs, logs
  docs/                  # Architecture and design docs
```

See [docs/architecture.md](docs/architecture.md) for the database architecture and design decisions.

## Local AI

The default Ollama model is `qwen2.5:1.5b`. Change `OLLAMA_MODEL` in your local `.env` if you want to use another model already installed in Ollama.

## Development Principles

- Localhost-first and local file storage.
- No paid AI APIs required.
- No Docker, cloud services, or microservices required.
- JavaScript/JSX frontend; no TypeScript.
- Job-source integrations must respect platform terms and access restrictions.
- CAPTCHA, MFA, and anti-automation controls must never be bypassed.

## Phase 8 Scheduling Notes

- The notification scheduler runs inside the FastAPI process and is intended for a single local Uvicorn worker. Multiple worker processes would each start their own in-process scheduler.
- Notification checks run at startup and then every six hours while the backend is running. They do not run while the backend is stopped.
- Job discovery remains manually triggered; the stored discovery-frequency preference is not yet connected to an automatic discovery schedule.
- No email, SMS, or external messages are sent. Notifications are stored locally in PostgreSQL.
- Runtime verification and migration execution have not yet been performed.
